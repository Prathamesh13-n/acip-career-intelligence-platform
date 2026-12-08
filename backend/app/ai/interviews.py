from collections import Counter

from . import ASSESSMENTS, ROLES


HR_QUESTIONS = [
    ("Describe a time you resolved a difficult team disagreement.", ["situation", "action", "result"]),
    ("Tell me about a deadline you were at risk of missing. How did you communicate the risk?",
     ["priority", "communicated", "result"]),
    ("Tell me about difficult feedback that changed how you worked.", ["feedback", "change", "outcome"]),
    ("Describe a time you had to learn a new skill for a project.", ["practice", "challenge", "result"]),
    ("Tell me about a mistake you made on a project and what you changed afterward.",
     ["responsibility", "lesson", "prevention"]),
]


def question_bank(role, style, level, difficulty):
    questions = HR_QUESTIONS if style == "HR" else [
        ASSESSMENTS[skill] for skill in ROLES[role] if skill in ASSESSMENTS
    ]
    if style == "Technical":
        questions.append((f"Walk through a {role} project and explain how you tested a key decision.",
                          ["design", "test", "result"]))
    for question, criteria in questions:
        if level == "Experienced":
            question += " Explain what you owned and how you measured the result."
        if difficulty == "Advanced":
            question += " Include a trade-off and describe how you validated your decision."
            criteria = [*criteria, "trade-off", "validated"]
        yield question, criteria


def starting_question(role, style, level, difficulty, history):
    previous = Counter()
    for interview in history:
        answers = interview["answers"]
        opening = answers[0]["question"] if answers else interview.get("question")
        if opening:
            previous[opening] += 1
    return min(question_bank(role, style, level, difficulty), key=lambda item: previous[item[0]])


def follow_up(answers, missing, data, history):
    used = {answer["question"] for answer in answers}
    earlier = {answer["question"] for interview in history for answer in interview["answers"]}
    earlier.update(interview.get("question") for interview in history)
    if missing:
        focus = missing[0]
        candidates = [
            (f"Explain how you would apply {focus} in that scenario.", missing),
            (f"Give a concrete example of how {focus} would affect your decision.", missing),
            (f"How would you check whether your approach to {focus} worked?", missing),
        ]
    else:
        candidates = [
            ("What trade-offs did you consider, and how would you test the outcome?", ["trade-off", "test", "outcome"]),
            ("What would you change if the same situation happened again? Explain how you would measure improvement.",
             ["change", "measure", "improvement"]),
        ]
    candidates.extend(question_bank(data["role"], data["style"], data.get("level"), data.get("difficulty")))
    fresh = [item for item in candidates if item[0] not in used]
    return next((item for item in fresh if item[0] not in earlier), fresh[0])
