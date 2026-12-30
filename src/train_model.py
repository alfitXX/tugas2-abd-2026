"""Phase 2B: evaluasi klasifikasi rubrik lemah berdasarkan judul berita."""

import argparse
import json
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pyarrow
import pyarrow.parquet as pq
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

INPUT = Path("data/processed/berita_teks_lokal.parquet")
REPORT = Path("data/model_metrics.json")
MODEL = Path("data/processed/model_rubrik_lokal.joblib")
PROFILE = Path("data/profile_processed.json")
LABELS = ("ekonomi_bisnis", "nasional_umum")
SEED = 42
HOLDOUT_SOURCE = "cnnindonesia"

PORTAL_MARKERS = re.compile(
    r"\b(?:cnbc\s*indonesia|cnn\s*indonesia|cnbc|cnn|tempo\.co|"
    r"jawapos(?:\.com)?|jawa\s+pos|okezone(?:\.com)?|"
    r"kumparan(?:\.com)?|suara\.com)\b",
    flags=re.IGNORECASE,
)


@dataclass(frozen=True)
class Record:
    id: str
    source: str
    label: str
    title: str


def normalize_title(title):
    """Kanonisasi judul dan hilangkan penanda outlet/URL yang eksplisit."""
    if not title:
        return ""
    title = unicodedata.normalize("NFKC", str(title)).casefold()
    title = re.sub(r"https?://\S+|www\.\S+", " ", title)
    title = PORTAL_MARKERS.sub(" ", title)
    title = re.sub(r"\d+", " angka ", title)
    title = re.sub(r"[^\w\s]|_", " ", title)
    return " ".join(title.split())


def prepare_records(rows):
    """Ambil kelas target, buang judul kosong, deduplikasi judul kanonis.

    Jika judul kanonis yang sama memiliki label berbeda, buang seluruh grup
    dari eksperimen karena ground truth lemah tersebut ambigu. Untuk label sama
    simpan satu representatif deterministik. Dengan demikian judul kanonis
    identik tidak mungkin muncul pada data latih dan data uji.
    """
    stats = {
        "input_rows": 0, "selected_target_rows": 0, "non_target_rows": 0,
        "empty_normalized_title_rows": 0, "conflicting_title_rows_removed": 0,
        "duplicate_same_label_rows_removed": 0,
    }
    groups = defaultdict(list)
    for row in rows:
        stats["input_rows"] += 1
        label = row["kategori"]
        if label not in LABELS:
            stats["non_target_rows"] += 1
            continue
        stats["selected_target_rows"] += 1
        title = normalize_title(row["judul"])
        if not title:
            stats["empty_normalized_title_rows"] += 1
            continue
        groups[title].append(Record(str(row["id"]), str(row["sumber"]), label, title))

    records = []
    for members in groups.values():
        if len({item.label for item in members}) != 1:
            stats["conflicting_title_rows_removed"] += len(members)
            continue
        records.append(min(members, key=lambda item: (item.id, item.source)))
        stats["duplicate_same_label_rows_removed"] += len(members) - 1

    records.sort(key=lambda item: (item.id, item.source))
    stats["eligible_rows"] = len(records)
    stats["class_counts"] = dict(sorted(Counter(r.label for r in records).items()))
    return records, stats


def read_local_titles(path):
    """Proyeksi hanya kolom yang dibutuhkan dari Parquet lokal."""
    parquet = pq.ParquetFile(path)
    required = ["id", "sumber", "kategori", "judul"]
    if not set(required).issubset(parquet.schema_arrow.names):
        raise ValueError("Parquet lokal tidak memiliki skema judul/rubrik yang diperlukan.")
    for batch in parquet.iter_batches(columns=required, batch_size=4096):
        yield from batch.to_pylist()


def build_model():
    # Representasi sparse; vocabulary/IDF hanya dipelajari dari data latih.
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2), max_features=20_000, min_df=2,
            sublinear_tf=True, dtype=np.float32,
        )),
        ("logistic_regression", LogisticRegression(
            solver="liblinear", class_weight="balanced", max_iter=1000,
            C=1.0, random_state=SEED,
        )),
    ])


def _metrics(y_true, y_pred):
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, labels=list(LABELS), average="macro", zero_division=0)),
        "classification_report": classification_report(
            y_true, y_pred, labels=list(LABELS), output_dict=True, zero_division=0,
        ),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=list(LABELS)).tolist(),
    }


def evaluate_experiment(train, test):
    train, test = list(train), list(test)
    if not train or not test:
        raise ValueError("Data latih dan uji tidak boleh kosong.")
    overlap = len({r.title for r in train} & {r.title for r in test})
    if overlap:
        raise ValueError("Kebocoran: judul kanonis yang sama terdapat pada train dan test.")
    if {r.label for r in train} != set(LABELS) or {r.label for r in test} != set(LABELS):
        raise ValueError("Kedua kelas harus tersedia pada data latih dan uji.")

    x_train, y_train = [r.title for r in train], [r.label for r in train]
    x_test, y_test = [r.title for r in test], [r.label for r in test]
    model = build_model()
    model.fit(x_train, y_train)
    pred = model.predict(x_test)

    baseline = DummyClassifier(strategy="most_frequent")
    baseline.fit(np.zeros((len(train), 1)), y_train)
    baseline_pred = baseline.predict(np.zeros((len(test), 1)))
    report = {
        "train_rows": len(train), "test_rows": len(test),
        "train_class_counts": dict(sorted(Counter(y_train).items())),
        "test_class_counts": dict(sorted(Counter(y_test).items())),
        "train_source_counts": dict(sorted(Counter(r.source for r in train).items())),
        "test_source_counts": dict(sorted(Counter(r.source for r in test).items())),
        "canonical_title_overlap": overlap,
        "vocabulary_size": len(model.named_steps["tfidf"].vocabulary_),
        "model": _metrics(y_test, pred),
        "majority_baseline": _metrics(y_test, baseline_pred),
    }
    return model, report


def train_and_evaluate(input_path=INPUT, report_path=REPORT, model_path=MODEL, profile_path=PROFILE):
    records, data_stats = prepare_records(read_local_titles(input_path))
    if not records:
        raise ValueError("Tidak ada judul berlabel yang layak digunakan.")
    raw_sha = None
    if profile_path is not None:
        profile = json.loads(Path(profile_path).read_text(encoding="utf-8"))
        if profile["clean_rows"] != data_stats["input_rows"]:
            raise ValueError("Jumlah baris Parquet lokal berbeda dari profil pipeline.")
        if not profile.get("matches_reference_sha256"):
            raise ValueError("Profil pipeline tidak cocok dengan snapshot dataset sumber.")
        raw_sha = profile["source_sha256"]

    train, test = train_test_split(
        records, test_size=0.20, random_state=SEED,
        stratify=[r.label for r in records],
    )
    primary_model, primary_report = evaluate_experiment(train, test)

    source_train = [r for r in records if r.source != HOLDOUT_SOURCE]
    source_test = [r for r in records if r.source == HOLDOUT_SOURCE]
    if ({r.label for r in source_train} == set(LABELS)
            and {r.label for r in source_test} == set(LABELS)):
        _, holdout_report = evaluate_experiment(source_train, source_test)
        holdout = {"status": "completed", "held_out_source": HOLDOUT_SOURCE, **holdout_report}
    else:
        holdout = {"status": "not_applicable", "held_out_source": HOLDOUT_SOURCE}

    report = {
        "task": "binary_weak_rubric_classification",
        "labels": list(LABELS),
        "ground_truth": "Label lemah rubrik URL asal, bukan anotasi manual topik.",
        "input_feature": "Judul ternormalisasi saja; URL, portal, tanggal, rubrik tidak masuk fitur.",
        "source_sha256": raw_sha,
        "software": {"scikit_learn": sklearn.__version__, "numpy": np.__version__, "pyarrow": pyarrow.__version__},
        "random_seed": SEED,
        "split_strategy": "Stratified 80/20 setelah deduplikasi judul kanonis; model tidak dituning pada test.",
        "model_config": {
            "algorithm": "TF-IDF + Logistic Regression",
            "ngram_range": [1, 2], "max_features": 20000, "min_df": 2,
            "sublinear_tf": True, "class_weight": "balanced",
            "solver": "liblinear", "C": 1.0, "max_iter": 1000,
        },
        "data_preparation": data_stats,
        "stratified_holdout": primary_report,
        "portal_holdout": holdout,
        "limitations": [
            "Rubrik URL adalah label lemah; metrik bukan validasi manual semantik/topik.",
            "Deduplikasi judul kanonis mengurangi kebocoran identik; judul paraphrase/kemiripan isi dapat tersisa.",
            "Tidak mencakup seluruh rubrik atau seluruh media Indonesia.",
            "Model dan vocabulary disimpan lokal; tidak dipublikasikan.",
        ],
    }

    report_path, model_path = map(Path, (report_path, model_path))
    report_path.parent.mkdir(parents=True, exist_ok=True)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(primary_model, model_path, compress=3)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=INPUT)
    parser.add_argument("--output", type=Path, default=REPORT)
    parser.add_argument("--model", type=Path, default=MODEL)
    parser.add_argument("--profile", type=Path, default=PROFILE)
    args = parser.parse_args()
    train_and_evaluate(args.input, args.output, args.model, args.profile)
    report = json.loads(args.output.read_text(encoding="utf-8"))
    main_result = report["stratified_holdout"]
    print(json.dumps({
        "data_preparation": report["data_preparation"],
        "train_rows": main_result["train_rows"], "test_rows": main_result["test_rows"],
        "accuracy": main_result["model"]["accuracy"],
        "macro_f1": main_result["model"]["macro_f1"],
        "majority_baseline_macro_f1": main_result["majority_baseline"]["macro_f1"],
        "confusion_matrix": main_result["model"]["confusion_matrix"],
        "portal_holdout_status": report["portal_holdout"]["status"],
        "portal_holdout_accuracy": report["portal_holdout"].get("model", {}).get("accuracy"),
        "portal_holdout_macro_f1": report["portal_holdout"].get("model", {}).get("macro_f1"),
        "report": str(args.output), "model_lokal": str(args.model),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
