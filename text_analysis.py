"""Basic text processing: frequent words, category suggestion, similar complaints."""
import re
from collections import Counter

CATEGORIES = ["Academics", "Transport", "Hostel", "Library", "Internet/IT",
              "Examination", "Administration", "Other"]

STOP_WORDS = set("""a an the and or but is are was were be been to of in on at for with from by this that these
those it its i we you they my our your their not no very so too can could would should will have has had do does
did there here when where which who what why how please sir madam also just than then as if about into out up
down over again still since last every all any some more most much many""".split())

CATEGORY_KEYWORDS = {
    "Academics": ["teacher", "lecture", "class", "course", "syllabus", "faculty", "assignment", "project",
                  "timetable", "attendance", "marks", "grading", "lab"],
    "Transport": ["bus", "transport", "route", "driver", "pickup", "van", "shuttle"],
    "Hostel": ["hostel", "room", "mess", "warden", "laundry", "dormitory", "boarding"],
    "Library": ["library", "book", "books", "librarian", "journal", "reading"],
    "Internet/IT": ["wifi", "internet", "network", "portal", "server", "computer", "password", "lms", "slow"],
    "Examination": ["exam", "exams", "paper", "result", "datesheet", "invigilator", "midterm", "final"],
    "Administration": ["fee", "fees", "challan", "admission", "office", "degree", "scholarship", "certificate"],
}


def clean_words(text):
    words = re.findall(r"[a-z']+", text.lower())
    return [w for w in words if len(w) > 2 and w not in STOP_WORDS]


def top_words(texts, n=15):
    counter = Counter()
    for t in texts:
        counter.update(clean_words(t))
    return counter.most_common(n)


def suggest_category(text):
    """Returns (category, matched_keywords). Falls back to 'Other'."""
    words = Counter(clean_words(text))
    best, best_score, best_hits = "Other", 0, []
    for cat, keys in CATEGORY_KEYWORDS.items():
        hits = [k for k in keys if k in words]
        score = sum(words[k] for k in hits)
        if score > best_score:
            best, best_score, best_hits = cat, score, hits
    return best, best_hits


def similarity(a, b):
    """Jaccard similarity of the word sets (0 to 1)."""
    sa, sb = set(clean_words(a)), set(clean_words(b))
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def group_similar(df, threshold=0.25):
    """Greedy grouping. df needs columns ref_no, subject, description."""
    texts = (df["subject"] + " " + df["description"]).tolist()
    refs = df["ref_no"].tolist()
    used, groups = set(), []
    for i in range(len(refs)):
        if i in used:
            continue
        members = [(refs[i], 1.0)]
        for j in range(i + 1, len(refs)):
            if j in used:
                continue
            s = similarity(texts[i], texts[j])
            if s >= threshold:
                members.append((refs[j], round(s, 2)))
                used.add(j)
        if len(members) > 1:
            used.add(i)
            groups.append({"leader": refs[i], "size": len(members),
                           "complaints": ", ".join(f"{r} ({s})" for r, s in members)})
    return sorted(groups, key=lambda g: -g["size"])
