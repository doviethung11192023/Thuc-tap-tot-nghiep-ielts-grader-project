"""Idempotent DB normalization script for Retest fixes: RT-BUG-01 (T3 S1 Q2), RT-BUG-03, RT-BUG-04."""
import argparse
import os
from pathlib import Path
from dotenv import load_dotenv
import psycopg2
import redis

LOCKED_TABLES = ("question_groups", "question_keys")

T3_S1_Q2_ID = "552ea3fb-ecb7-42f2-93d0-a59970274965"
T3_S1_Q2_EXPLANATION = """### Step 1 — Check the word limit
_Start by checking the instruction to see how many words your answer can have._
**Instructions:**
> The answer must be **NO MORE THAN TWO WORDS AND/OR A NUMBER**.
**Word limit rules:**
- ✅ Up to two words
- ✅ A number on its own
- ✅ Up to two words + a number
- ❌ Three or more words
- ❌ A paraphrase or synonym
⚠️ *Going over the word limit or mis-spelling the word makes the answer wrong, even when the meaning is right.*
### Step 2 — Read the question and highlight keywords
_Read across the columns to see what each one holds, then find which cell has the gap._
→ *Table topic: Four available apartments for rent*
**Table structure:**
- Address: the street name where each apartment is located
- Rooms / Facilities / Provided stuff: apartment features
- Rental fee: monthly rent in dollars — this gap is here
- Drawback: downside of the property
**Table cell:**
> Beatle Road
> Rental fee: $ ............
→ *The dollar sign ($) is already printed before the blank, so write only the monthly rental amount.*
### Step 3 — Predict the word form
_Look at the words around the gap and decide what kind of word or number belongs there before listening._
ℹ️ *NUMBER — monthly rental fee in dollars after '$'.*
### Step 4 — Listen and write the answer
_Follow the table row by row and listen for the exact monthly rent._
Located in **the recording**:
> "Well, it's **$435 a month** including Internet and utilities."
| Clue in the question | Phrase in the recording | Link & reasoning |
|---|---|---|
| Rental fee ($ ______) | "it's $435 a month including Internet and utilities" | **✅** — The agent quotes 435 dollars per month after Joseph asks "How much?". |
**Completed cell:**
> Beatle Road
> $ **435**
✅ **Answer: 435** — Since '$' is already printed on the question sheet, write **435** (or **435 a month**).
**Verification:**
- ✅ Format: '435' is a valid number without repeating the printed '$' sign.
- ✅ Word count: 1 number."""

TEMPLATE_FIXES: dict[str, tuple[str, str]] = {
    "c515dba3-b05a-4079-addf-dbb68cee72d3": (
        "Listening Test 7 S1 Q1-10",
        "\n".join([
            "Job Enquiry",
            "Name: Fredie Lee",
            "Location: {{1}} Island",
            "Starting date: {{2}}",
            "Age: 17",
            "Four vacancies for {{3}}",
            "Pay: 5.52 per hour",
            "Qualities required: ability to {{4}}",
            "Duties:",
            "+ Offer table service",
            "+ Look after {{5}}",
            "Extra advantage: ability of the candidate to {{6}}",
            "Benefits:",
            "+ free transport after {{7}} PM",
            "+ a {{8}} will be provided",
            "Interview arranged for: {{9}} at 10:00 AM",
            "Need to take",
            "+ a reference letter from employer",
            "+ a bank statement",
            "+ the application form with a {{10}}",
        ]),
    ),
    "28e1bd03-6322-4a3f-a7d7-3a397696c1b1": (
        "Reading Test 3 S2 Q14-19",
        "\n".join([
            "Step one: combination of {{14}} and organic material, with sufficient {{15}} to create a thick mixture",
            "↓",
            "sun dried",
            "Step two: pack {{16}} around the cylinders",
            "Place them in {{17}} which acts as burning fuel",
            "↓",
            "for firing (maximum temperature: {{18}} )",
            "filter being baked in under {{19}}",
        ]),
    ),
}

EVIDENCE_FIXES: dict[str, tuple[str, str]] = {
    "0c1fb611-548b-4603-817c-1dcc04f538a9": (
        "Listening T1 S3 Q29",
        "So I'm going to look into packaging for cookies and how the materials they use will affect the image and in turn sales.",
    ),
    "1eca1de8-86f2-4b3e-b05f-ad7ac8cdef15": (
        "Listening T1 S4 Q39",
        "You'll notice this gear shifting mechanism is attached to the back wheel.",
    ),
    "ca7cf7c2-b0f6-4817-826e-32856a285a6b": (
        "Listening T1 S4 Q40",
        "So you can put it on a higher gear for downhill and a lower gear for uphill travel to make it easier to climb that slope.",
    ),
    T3_S1_Q2_ID: (
        "Listening T3 S1 Q2",
        "Well, it's $435 a month including Internet and utilities.",
    ),
    "aa85f13c-5323-4f3b-a91e-0d6379d7a836": (
        "Listening T5 S3 Q28",
        "However, the system is capable of doing the work of hundreds of people. This would, therefore, significantly lower labor costs.",
    ),
    "cb1c60ad-3a9a-464c-93a9-3559b993a57a": (
        "Listening T5 S3 Q30",
        "The system is very interactive and allows clients to easily browse the furniture catalog, which will save them a lot of time.",
    ),
    "aa9047d2-b9af-4425-8b8d-fb449559d340": (
        "Listening T8 S3 Q30",
        "I think it's important that we list all of the differences between active and extinct volcanoes as there will definitely be a question on this topic.",
    ),
    "344db11b-1ea7-4790-874b-2e3959a79b16": (
        "Listening T9 S2 Q11",
        "If you look carefully up there, on the other side of the restaurant, there's a state of the art spa facility just next to the grove of palm trees, where guests can have treatments including massage or detoxify their body in the steam room.",
    ),
    "276b1774-2d9e-4a8c-89c5-4450b3cf7e4e": (
        "Reading T6 S1 Q11",
        "Dugongs are semi-nomadic, often travelling long distances in search of food, but staying within a certain range their entire life.",
    ),
}


def build_test9_s1_template(current: str) -> str:
    """Tách riêng dòng đầu đang gộp 5 trường của Listening Test 9 S1."""
    if "\nName: Anna Lumley" in current:
        return current
    prefix = (
        "INCIDENT REPORT Name: Anna Lumley Telephone: {{1}} Date of arrival: {{2}} "
        "Address: 235 {{3}} Road, East sea The total value of insurance: $ {{4}} Missing items:"
    )
    replacement = "\n".join([
        "INCIDENT REPORT",
        "Name: Anna Lumley",
        "Telephone: {{1}}",
        "Date of arrival: {{2}}",
        "Address: 235 {{3}} Road, East sea",
        "The total value of insurance: $ {{4}}",
        "Missing items:",
    ])
    return current.replace(prefix, replacement, 1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fix L/R keys, templates, and evidences.")
    parser.add_argument("--apply", action="store_true", help="Apply DB changes (default is dry-run)")
    args = parser.parse_args()

    backend_dir = Path(__file__).resolve().parents[1]
    load_dotenv(backend_dir / ".env")
    conn = psycopg2.connect(os.environ["SUPABASE_DB_URL"])
    conn.autocommit = False
    cur = conn.cursor()
    cur.execute("SET search_path TO public")

    changes: list[tuple[str, str, str, str, object]] = []

    try:
        # 1. Templates (RT-BUG-04)
        for gid, (label, new_tpl) in TEMPLATE_FIXES.items():
            cur.execute("SELECT template FROM public.question_groups WHERE id = %s", (gid,))
            row = cur.fetchone()
            old_tpl = row[0] if row else None
            if row and old_tpl != new_tpl:
                changes.append(("template", label, gid, f"nl {str(old_tpl).count(chr(10))} -> {new_tpl.count(chr(10))}", (new_tpl, gid)))

        t9_gid = "422cece6-a810-46ed-b4b7-1d528ab7a5b5"
        cur.execute("SELECT template FROM public.question_groups WHERE id = %s", (t9_gid,))
        row = cur.fetchone()
        if row and row[0]:
            new_t9 = build_test9_s1_template(row[0])
            if new_t9 != row[0]:
                changes.append(("template", "Listening Test 9 S1 Q1-10", t9_gid, f"nl {row[0].count(chr(10))} -> {new_t9.count(chr(10))}", (new_t9, t9_gid)))

        # 2. Listening T3 S1 Q2 key + explanation (RT-BUG-01 + RT-BUG-03)
        cur.execute("SELECT accepted_answers, explanation FROM public.question_keys WHERE question_id = %s", (T3_S1_Q2_ID,))
        row = cur.fetchone()
        target_answers = ["435", "435 a month"]
        if row:
            cur_ans, cur_exp = row
            if cur_ans != target_answers:
                changes.append(("accepted_answers", "Listening T3 S1 Q2", T3_S1_Q2_ID, f"{cur_ans} -> {target_answers}", (target_answers, T3_S1_Q2_ID)))
            if not (cur_exp or "").strip():
                changes.append(("explanation", "Listening T3 S1 Q2", T3_S1_Q2_ID, f"empty -> {len(T3_S1_Q2_EXPLANATION)} chars", (T3_S1_Q2_EXPLANATION, T3_S1_Q2_ID)))

        # 3. Evidence backfill + Reading T6 Q11 / Q40 alignment (RT-BUG-03)
        for qid, (label, new_ev) in EVIDENCE_FIXES.items():
            cur.execute("SELECT evidence FROM public.question_keys WHERE question_id = %s", (qid,))
            row = cur.fetchone()
            cur_ev = row[0] if row else None
            if row and cur_ev != new_ev:
                changes.append(("evidence", label, qid, f"{(cur_ev or '')[:40]!r} -> {new_ev[:60]!r}", (new_ev, qid)))

        q40_id = "138e99b3-969b-4a93-a8b9-25a7a9fdc0f2"
        cur.execute("SELECT evidence FROM public.question_keys WHERE question_id = %s", (q40_id,))
        row = cur.fetchone()
        if row and row[0] and "super-high-quality" in row[0]:
            fixed_q40 = row[0].replace("super-high-quality", "super- high-quality")
            changes.append(("evidence", "Reading T6 S3 Q40", q40_id, "align hyphen spacing to passage", (fixed_q40, q40_id)))

        print(f"Found {len(changes)} pending DB change(s):")
        for kind, label, rid, desc, _ in changes:
            print(f"  - [{kind}] {label} ({rid}): {desc}")

        if not args.apply:
            print("DRY-RUN complete. Pass --apply to commit changes.")
            conn.rollback()
            return

        if not changes:
            print("No changes needed.")
            return

        for tbl in LOCKED_TABLES:
            cur.execute(f"ALTER TABLE public.{tbl} DISABLE TRIGGER block_published_edit")

        for kind, _, _, _, payload in changes:
            if kind == "template":
                cur.execute("UPDATE public.question_groups SET template = %s WHERE id = %s", payload)
            elif kind == "accepted_answers":
                cur.execute("UPDATE public.question_keys SET accepted_answers = %s WHERE question_id = %s", payload)
            elif kind == "explanation":
                cur.execute("UPDATE public.question_keys SET explanation = %s WHERE question_id = %s", payload)
            elif kind == "evidence":
                cur.execute("UPDATE public.question_keys SET evidence = %s WHERE question_id = %s", payload)

        for tbl in LOCKED_TABLES:
            cur.execute(f"ALTER TABLE public.{tbl} ENABLE TRIGGER block_published_edit")
        conn.commit()
        print("APPLIED and COMMITTED successfully!")

        # Verify triggers are re-enabled
        cur.execute("""
            SELECT c.relname, t.tgenabled
            FROM pg_trigger t
            JOIN pg_class c ON c.oid = t.tgrelid
            WHERE t.tgname = 'block_published_edit' AND c.relname = ANY(%s)
        """, (list(LOCKED_TABLES),))
        print("Trigger status:", cur.fetchall())

    except Exception:
        conn.rollback()
        try:
            for tbl in LOCKED_TABLES:
                cur.execute(f"ALTER TABLE public.{tbl} ENABLE TRIGGER block_published_edit")
            conn.commit()
        except Exception:
            pass
        raise
    finally:
        cur.close()
        conn.close()

    if args.apply:
        try:
            r = redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379/0"))
            new_ver = r.incr("student-content:version")
            for pat in ("admin:statistics:*", "profile_*"):
                keys = list(r.scan_iter(pat))
                if keys:
                    r.delete(*keys)
            print(f"Redis invalidated; student-content:version={new_ver}")
        except Exception as exc:
            print("Redis invalidation skipped:", exc)


if __name__ == "__main__":
    main()
