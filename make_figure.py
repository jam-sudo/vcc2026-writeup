"""Regenerate the two score charts with `python make_figure.py`."""
from html import escape
from pathlib import Path

# Selected validation entries in submission order, rounded to four decimals.
ENTRIES = [
    ("First transfer model", 0.0636),
    ("Unshrunk averaging", 0.0739),
    ("Pooled controls", 0.0900),
    ("KOLF, GO, identity fixes", 0.1028),
    ("Orion, weights and D1", 0.1267),
    ("Effect amplitude × 1.3", 0.1362),
    ("Gene set + shrinkage", 0.1471),
    ("Output + ridge", 0.1822),
    ("10-axis deflation", 0.1876),
    ("Bulk amplitude 0.6", 0.1926),
    ("Rank-16 + rematch", 0.1938),
    ("Best entry (P40)", 0.1945),
]
NEXT_SCORE = 0.1927
TICKS = (0.06, 0.13, 0.20)


def score_x(score):
    return 208 + 106 * (score - TICKS[0]) / (TICKS[-1] - TICKS[0])


assert all(TICKS[0] <= score <= TICKS[-1] for _, score in ENTRIES)

scores = ". ".join(f"{label} {score:.4f}" for label, score in ENTRIES)
ticks = []
for score in TICKS:
    x = score_x(score)
    ticks.append(f'      <line x1="{x:g}" y1="121" x2="{x:g}" y2="494" stroke="#bdcdd5"/>')
    ticks.append(f'      <text x="{x:g}" y="113" text-anchor="middle">{score:.2f}</text>')

rows = []
for i, (label, score) in enumerate(ENTRIES):
    y = 144 + 30 * i
    endpoint = i in (0, len(ENTRIES) - 1)
    weight = 700 if endpoint else 400
    radius = 5.5 if endpoint else 4
    rows.append(f'''      <g font-weight="{weight}">
        <text x="20" y="{y + 5}">{escape(label)}</text>
        <circle cx="{score_x(score):.2f}" cy="{y}" r="{radius:g}" fill="#176184"/>
        <text x="380" y="{y + 5}" text-anchor="end">{score:.4f}</text>
      </g>''')

description = (
    f"Horizontal dot plot of {len(ENTRIES)} selected entries in submission order. "
    f"Each score is the mean of six scaled validation metrics. {scores}. "
    "Some entries combine several changes. Other attempts include lower scores and repeats. "
    f"P41, submitted after the best entry, scored {NEXT_SCORE:.4f}."
)
tick_markup = "\n".join(ticks)
row_markup = "\n".join(rows)
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="480" height="708" viewBox="0 0 400 590" role="img" aria-labelledby="title" aria-describedby="desc" lang="en" xml:lang="en">
  <title id="title">VCC 2026 validation board scores</title>
  <desc id="desc">{escape(description)}</desc>
  <rect width="400" height="590" fill="#ffffff"/>
  <g font-family="Arial, Helvetica, sans-serif" fill="#172e3c">
    <text x="20" y="42" font-size="28" font-weight="700">Validation board scores</text>
    <g fill="#455e6b" font-size="16">
      <text x="20" y="67">{len(ENTRIES)} selected entries in submission order</text>
      <text x="20" y="87">Mean of six scaled metrics</text>
    </g>
    <rect x="10" y="130" width="380" height="28" rx="5" fill="#eaf3f7"/>
    <rect x="10" y="460" width="380" height="28" rx="5" fill="#eaf3f7"/>
    <g fill="#455e6b" font-size="15">
{tick_markup}
      <text x="380" y="113" text-anchor="end" font-weight="700">Score</text>
    </g>
    <g font-size="16">
{row_markup}
    </g>
    <path d="M20 503H380" stroke="#bdcdd5"/>
    <g fill="#455e6b" font-size="16">
      <text x="20" y="526">Some entries combine several changes.</text>
      <text x="20" y="548">Other attempts include lower scores and repeats.</text>
      <text x="20" y="570">The next entry, P41, fell to {NEXT_SCORE:.4f}.</text>
    </g>
  </g>
</svg>
'''

out = Path(__file__).with_name("board-progress.svg")
out.write_text(svg, encoding="utf-8", newline="\n")
print(out)

# Final-panel scaled scores, rounded to match the results table.
metrics = [
    ("Target ranking (PDS)", 0.7034),
    ("Direction reach", 0.1435),
    ("Fold-change accuracy", 0.1314),
    ("Pooled expression (MSE)", 0.1253),
    ("Direction fidelity", 0.0135),
    ("DE overlap", -0.0201),
]
assert round(sum(score for _, score in metrics) / len(metrics), 4) == 0.1828

bars = []
descriptions = []
zero_x = 35
for i, (label, score) in enumerate(metrics):
    value = f"{score:.4f}".replace("-", "−")
    descriptions.append(f"{label} {value}")
    y = 84 + i * 46
    width = abs(score) * 425
    x = zero_x if score >= 0 else zero_x - width
    color = "#176184" if score >= 0 else "#964623"
    bars.append(f'''    <text x="16" y="{y}">{escape(label)}</text>
    <text x="383" y="{y}" text-anchor="end">{value}</text>
    <rect x="{x:.2f}" y="{y + 5}" width="{width:.2f}" height="10" fill="{color}"/>
    <path d="M{zero_x} {y + 4}v12" stroke="#455e6b"/>''')

out = Path(__file__).with_name("p50-metrics.svg")
out.write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="480" height="420" viewBox="0 0 400 350" role="img" aria-labelledby="title desc" lang="en">
  <title id="title">P50 on the final panel</title>
  <desc id="desc">{escape(". ".join(descriptions))}.</desc>
  <rect width="400" height="350" fill="#fff"/>
  <g font-family="Arial, Helvetica, sans-serif" font-size="16" fill="#172e3c">
    <text x="16" y="33" font-size="25" font-weight="700">P50 on the final panel</text>
    <text x="16" y="56" fill="#455e6b">Zero = the line’s mean knockdown response</text>
{chr(10).join(bars)}
  </g>
</svg>
''', encoding="utf-8", newline="\n")
print(out)
