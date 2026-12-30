"""Presentation helpers for news aggregates; no network or ML training."""

from collections import defaultdict
from datetime import date, timedelta

PORTALS = {
    "cnbcindonesia": "CNBC Indonesia",
    "cnnindonesia": "CNN Indonesia",
    "jawapos": "JawaPos",
    "kumparan": "Kumparan",
    "okezone": "Okezone",
    "suara": "Suara",
    "tempo": "Tempo",
}
CATEGORIES = {
    "ekonomi_bisnis": "Ekonomi & bisnis",
    "gaya_hidup": "Gaya hidup",
    "hiburan": "Hiburan",
    "nasional_umum": "Nasional & umum",
    "olahraga": "Olahraga",
    "otomotif": "Otomotif",
    "regional": "Regional",
    "tidak_terpetakan": "Tidak terpetakan",
}
DAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def portal(value):
    return PORTALS.get(value, value)


def category(value):
    return CATEGORIES.get(value, value.replace("_", " ").capitalize())


def number(value, decimals=0):
    if value is None:
        return "—"
    return f"{value:,.{decimals}f}".translate(str.maketrans(",.", ".,"))


def percent(part, total, decimals=1):
    return f"{number(100 * part / total, decimals)}%" if total else "—"


def by_day(rows):
    """Roll up portal-day aggregates, preserving actual observed days only."""
    counts = defaultdict(int)
    for row in rows:
        counts[row["hari"]] += int(row["jumlah"])
    return sorted(counts.items())


def broken_line(points):
    """Add an explicit break between nonconsecutive calendar days."""
    x, y = [], []
    previous = None
    for raw_day, count in points:
        day = date.fromisoformat(raw_day) if isinstance(raw_day, str) else raw_day
        if previous is not None and day - previous > timedelta(days=1):
            x.append(None)
            y.append(None)
        x.append(day.isoformat())
        y.append(int(count))
        previous = day
    return x, y


def heatmap_values(rows):
    """Missing hour/day combinations mean no records in the filtered corpus."""
    matrix = [[0] * 24 for _ in range(7)]
    for row in rows:
        matrix[int(row["hari_iso"]) - 1][int(row["jam_utc"])] = int(row["jumlah"])
    return matrix


def _leaders(rows, name_key, count_key, formatter):
    top = max(row[count_key] for row in rows)
    names = [formatter(row[name_key]) for row in rows if row[count_key] == top]
    return ", ".join(names), top


def insights(summary, sources, categories, daily, keywords):
    """Narratives from the current filters, not static claims about all media."""
    total = summary["total_artikel"]
    if not total:
        return []
    result = [
        f"**Cakupan filter.** Terdapat {number(total)} artikel dari "
        f"{number(summary['total_portal'])} portal dalam "
        f"{number(summary['hari_teramati'])} hari teramati. "
        "Angka ini menunjukkan cakupan korpus terfilter, bukan seluruh berita Indonesia."
    ]
    if sources:
        names, top = _leaders(sources, "sumber", "jumlah", portal)
        result.append(
            f"**Kontribusi portal.** {names} memiliki jumlah tertinggi: "
            f"{number(top)} artikel per portal ({percent(top, total)}). "
            "Perbandingan menunjukkan komposisi sampel, bukan peringkat popularitas media."
        )
    if categories:
        names, top = _leaders(categories, "kategori", "jumlah", category)
        result.append(
            f"**Rubrik dominan.** {names} tercatat paling banyak: "
            f"{number(top)} artikel per rubrik ({percent(top, total)}). "
            "Rubrik berasal dari pemetaan URL sumber, bukan anotasi isi artikel."
        )
    if daily:
        peak = max(count for _, count in daily)
        dates = [str(day) for day, count in daily if count == peak]
        suffix = f" dan {len(dates) - 3} tanggal lain" if len(dates) > 3 else ""
        result.append(
            f"**Puncak volume.** {', '.join(dates[:3])}{suffix} mencatat "
            f"{number(peak)} artikel per tanggal ({percent(peak, total)}). "
            "Hari yang tidak teramati tidak dianggap sebagai nol publikasi."
        )
    valid = int(summary["artikel_dengan_isi"])
    missing = total - valid
    mean = summary["rata_panjang_kata"]
    length = (
        f"Rata-rata panjang artikel yang memiliki isi adalah {number(mean, 1)} kata. "
        if mean is not None else "Rata-rata panjang tidak tersedia. "
    )
    result.append(
        f"**Kualitas isi.** {number(valid)} artikel memiliki isi terukur "
        f"({percent(valid, total)}); {number(missing)} lainnya tidak. "
        + length + "Statistik panjang tidak menganggap isi kosong sebagai teks nol kata."
    )
    if keywords:
        names, top = _leaders(keywords, "kata_kunci", "jumlah_artikel", str.title)
        result.append(
            f"**Kata kunci tematik.** {names} terdapat pada "
            f"{number(top)} artikel per kata kunci ({percent(top, total)}). "
            "Satu artikel dapat memuat beberapa kata kunci; hasil bukan persentase topik eksklusif."
        )
    else:
        result.append(
            "**Kata kunci tematik.** Tidak ditemukan pasangan kata kunci untuk "
            "filter ini. Hal ini bukan berarti artikel tidak membahas tema lain."
        )
    return result
