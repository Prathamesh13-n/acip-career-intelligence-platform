from collections import Counter
from random import randint, shuffle

from . import ASSESSMENTS, ROLES


HR_QUESTIONS = [
    ('Describe a time you resolved a difficult team disagreement.', ['situation', 'action', 'result'],
     'Two teammates disagreed on who owned a release task. I asked each to describe the situation, then agreed an action with one owner and one reviewer. The result was a handoff both could repeat.'),
    ('Tell me about a deadline you were at risk of missing. How did you communicate the risk?', ['priority', 'communicated', 'result'],
     'A dependency threatened our deadline. I made the release blocker the priority, communicated the risk to the lead, and proposed moving a cosmetic change. The result was a smaller release delivered on time.'),
    ('Tell me about difficult feedback that changed how you worked.', ['feedback', 'change', 'outcome'],
     'My reviewer said my bug reports lacked reproduction steps. I asked for specific feedback, made a change to the report template, and checked the outcome by tracking whether developers needed fewer clarifications.'),
    ('Describe a time you had to learn a new skill for a project.', ['practice', 'challenge', 'result'],
     'I needed SQL for a class dashboard. My main challenge was duplicate rows after joins. I used a tiny practice dataset with known totals, and the result was a report I could reconcile to the source.'),
    ('Tell me about a mistake you made on a project and what you changed afterward.', ['responsibility', 'lesson', 'prevention'],
     'I shipped a spreadsheet with duplicate rows. I took responsibility and corrected the report. The lesson was to verify unique keys, so I added a prevention check to the import.'),
    ('Describe a time you handled competing deadlines.', ['priority', 'deadline', 'trade-off'],
     'I ranked two tasks by business priority and confirmed each deadline with the owners. I explained the trade-off of delaying a cosmetic update and secured agreement before moving it.'),
    ('Tell me about a project where the requirements changed suddenly.', ['scope', 'communication', 'plan'],
     'A new approval step changed our scope halfway through a project. I updated the delivery plan and agreed on a single communication channel for changes with the stakeholder.'),
    ('Describe a time you helped a struggling teammate.', ['support', 'collaboration', 'outcome'],
     'A teammate was stuck on a query. I offered support by pairing on two sample rows and left the final fix with them. That collaboration improved the outcome because they could troubleshoot the next query independently.'),
    ('Tell me about a decision you made with incomplete information.', ['assumption', 'risk', 'evidence'],
     'I had to choose a report refresh interval before usage data was available. I documented my assumption, picked a reversible default to control risk, and collected evidence from actual refresh requests after launch.'),
    ('Explain how you handled an unrealistic stakeholder request.', ['expectation', 'alternative', 'agreement'],
     'A stakeholder wanted every dashboard filter by Friday. I clarified the expectation, proposed an alternative with the two most-used filters, and got agreement to review the remaining work the following week.'),
    ('Describe a time you took ownership of a task outside your duties.', ['initiative', 'ownership', 'result'],
     'I took the initiative to write a missing setup guide when new contributors repeatedly got stuck. I asked the maintainer about ownership of updates, and the result was an onboarding page the team could maintain.'),
    ('Tell me how you communicated bad news to a stakeholder.', ['impact', 'options', 'next steps'],
     'When a delivery slipped, I explained the impact first. I presented options to reduce scope or move the date, then agreed on next steps and a time for the next update.'),
    ('Describe a time you persuaded someone without formal authority.', ['evidence', 'persuasion', 'agreement'],
     'I used evidence from recurring support requests to propose updating the setup guide. For persuasion, I showed a short before-and-after example and asked the team for agreement to run a trial.'),
    ('Tell me about a time you delegated work successfully.', ['responsibility', 'follow-up', 'outcome'],
     'I delegated responsibility for preparing demo data and agreed on what done meant. A brief follow-up caught a missing scenario early, and the outcome was a complete demo ready for rehearsal.'),
    ('Describe a time you improved a recurring team process.', ['baseline', 'change', 'measure'],
     'Our review queue averaged several days at baseline. I made one change by assigning a daily reviewer, then used time to first review to measure whether it helped.'),
    ('Tell me about a project where priorities conflicted across teams.', ['alignment', 'trade-off', 'decision'],
     'A delivery team wanted speed while support wanted more testing. I wrote down the trade-off, got alignment on the riskiest workflows, and recorded the decision to pilot before a broad release.'),
    ('Describe how you handled an ambiguous assignment.', ['questions', 'assumption', 'deliverable'],
     'I asked questions about the audience and success criteria, confirmed my assumption about the data period, and shared a draft deliverable for feedback before building the final report.'),
    ('Tell me about a time you asked for help early.', ['blocker', 'support', 'result'],
     'After isolating a blocker to an access issue, I asked the owner for support with a concise reproduction. The result was that they fixed permissions while I worked on an independent task.'),
    ('Describe a time you gave constructive feedback.', ['example', 'feedback', 'follow-up'],
     'I shared a specific example of a handoff that was missing a decision. I framed the feedback around its effect and scheduled a follow-up to see whether the new handoff format helped.'),
    ('Tell me about a project that failed despite your preparation.', ['cause', 'lesson', 'change'],
     'My planned demo failed because the test account lacked access. After identifying the cause, I took the lesson into the next release and made a change to rehearse with a fresh account.'),
    ('Describe a time you protected quality under time pressure.', ['risk', 'scope', 'quality'],
     'With little time left, I reviewed the main data-loss risk. I reduced scope to protect quality and ran the critical-path tests before releasing.'),
    ('Tell me how you made a technical topic clear to a new audience.', ['audience', 'example', 'understanding'],
     'I asked what the audience already knew, used a shopping cart as an example for database transactions, and checked understanding by asking them to explain what should happen if payment fails.'),
    ('Describe a time you dealt with an unhappy customer or stakeholder.', ['listen', 'impact', 'resolution'],
     'I chose to listen before proposing a fix. I confirmed the impact of the delay, offered a workaround, and followed through on the resolution at the time I promised.'),
    ('Tell me about a contribution you can measure.', ['baseline', 'metric', 'result'],
     'I tracked median setup time as the metric, recorded a baseline before changing the docs, and compared the result using the same task and fresh environments.'),
    ('Describe a time you disagreed with a decision and then supported it.', ['concern', 'alignment', 'execution'],
     'I raised my concern about the initial plan, then checked alignment after the team decided. During execution I supported the shared plan and agreed on a checkpoint to revisit the risk.'),
    ('Tell me about a time you handled confidential information.', ['access', 'policy', 'privacy'],
     'I followed the data privacy policy by limiting access to the assigned reviewers and sharing an anonymized summary for everyone else.'),
    ('Describe how you supported someone during a team transition.', ['handoff', 'documentation', 'support'],
     "Before a teammate left, I arranged a handoff, updated the documentation with known failure modes, and offered support during the incoming owner's first run."),
    ('Tell me about a time you identified a risk others missed.', ['signal', 'impact', 'mitigation'],
     'A rise in retries was an early signal even though requests still succeeded. I explained the potential impact and proposed mitigation through a load check and an alert threshold.'),
    ('Describe a time your first solution was rejected.', ['feedback', 'alternative', 'result'],
     'My first proposal relied on a tool the team could not maintain. I asked for feedback, proposed an alternative using the existing stack, and the result was a plan the team could support.'),
    ('Tell me about a time you mentored someone and measured their progress.', ['goal', 'practice', 'progress'],
     'We set a goal to write an isolated test independently. I provided a small practice task and measured progress by reviewing the second test without offering step-by-step prompts.'),
]


TECHNICAL_QUESTIONS = [
    ('How would you investigate a result that changed despite identical input?', ['reproduce', 'environment', 'logging'],
     'I would reproduce the issue with a fixed input and seed, record the environment and dependency versions, and add targeted logging around the first intermediate value that differs.'),
    ('How would you validate data before processing a batch?', ['schema', 'validation', 'reject'],
     'I would define a schema for required fields and acceptable ranges. During validation I would reject invalid rows with a reason and reconcile accepted and rejected counts.'),
    ('What would you test before releasing a change to an existing workflow?', ['regression', 'edge case', 'rollback'],
     'I would run a regression test for the normal path, an edge case around the changed boundary, and rehearse rollback using the previous version before shipping.'),
    ('How would you find the cause of a performance regression?', ['baseline', 'profile', 'bottleneck'],
     'I would compare against a baseline on the same workload, profile the slow path, and measure the suspected bottleneck again after changing one thing.'),
    ('How would you decide whether to cache a frequently read result?', ['latency', 'expiration', 'invalidation'],
     'I would measure latency and how often the underlying value changes. I would set an expiration based on how stale it can safely get and trigger invalidation when the source changes.'),
    ('How would you handle a dependency that fails intermittently?', ['timeout', 'retry', 'backoff'],
     'I would set a timeout and retry only transient failures, with bounded exponential backoff and jitter. Permanent failures would surface immediately.'),
    ('How would you prevent a retried operation from creating duplicates?', ['idempotency', 'unique', 'transaction'],
     'I would use an idempotency key protected by a unique constraint and save the result in the same transaction. A duplicate request can return the recorded result.'),
    ('How would you diagnose why a change works locally but fails in production?', ['configuration', 'version', 'logs'],
     'I would compare configuration and dependency version information, then use request IDs to find the relevant production logs without exposing secrets.'),
    ('How would you protect configuration containing sensitive values?', ['environment', 'secret', 'rotation'],
     "I would inject each secret from a managed store or environment at runtime, limit the service's access, and plan rotation with an overlap while clients switch."),
    ('How would you review a pull request that changes a shared component?', ['compatibility', 'test', 'caller'],
     'I would identify each caller, review compatibility with existing inputs and outputs, and run a test through the oldest supported calling path.'),
    ('How would you verify that a data migration preserved all records?', ['count', 'validation', 'rollback'],
     'I would compare row count by partition, run validation on IDs and important totals, and rehearse rollback before switching reads to the migrated table.'),
    ('How would you investigate missing values in a report?', ['source', 'missing', 'validation'],
     'I would compare report values to the raw source, track where missing rows first appear through joins and filters, and add a validation check at that step.'),
    ('How would you keep a scheduled task from running twice at the same time?', ['lock', 'schedule', 'concurrency'],
     'I would configure the schedule and use a shared lock to handle concurrency across workers, with a lease timeout so a crash cannot block future runs forever.'),
    ('What would you include in logs to make troubleshooting easier?', ['timestamp', 'correlation', 'error'],
     'I would include a UTC timestamp, log level, correlation ID and useful error context, while avoiding sensitive payloads and tokens.'),
    ('How would you test software when a dependency is unavailable?', ['mock', 'failure', 'integration'],
     'I would mock the dependency for timeout and failure cases and keep an integration test with a real or sandbox dependency to catch contract drift.'),
    ('How would you measure whether a new feature improved a workflow?', ['metric', 'baseline', 'comparison'],
     'I would select a metric tied to the user goal, capture a baseline, and make a comparison using similar traffic and a predefined evaluation period.'),
    ('How would you reduce the memory cost of processing a large input?', ['streaming', 'batch', 'memory'],
     'I would use streaming input and write results in a bounded batch, measuring peak memory to ensure it stays stable as input grows.'),
    ('How would you make an error message useful for the user and support team?', ['message', 'context', 'logging'],
     'I would provide a short user-facing message with a recovery step and a reference ID. Internal logging would capture the technical context without exposing it in the UI.'),
    ('How would you plan a safe rollout for a risky change?', ['staged', 'monitor', 'rollback'],
     'I would use a staged rollout, monitor error rates and key workflows, and set a clear threshold for rollback to the known-good version.'),
    ('How would you identify which part of a multi-step workflow is slow?', ['timing', 'trace', 'bottleneck'],
     'I would add timing around each step, use a trace ID to connect the measurements, and identify the bottleneck by comparing typical and slow requests.'),
    ('How would you check that two reports use the same definition of a metric?', ['definition', 'filter', 'aggregation'],
     'I would compare the metric definition, date and status filter, and aggregation level, then calculate both reports for a tiny dataset with known totals.'),
    ('How would you handle backward compatibility when changing a data format?', ['schema', 'version', 'migration'],
     'I would add a format version, keep the reader compatible with the previous schema during migration, and test both formats before removing older support.'),
    ('How would you choose between automating a process and keeping it manual?', ['frequency', 'cost', 'risk'],
     'I would compare task frequency, manual effort and implementation cost. I would prioritize a stable, high-frequency task where the automation risk is manageable.'),
    ('How would you document the steps for recovering from a failed deployment?', ['rollback', 'verification', 'owner'],
     'I would specify the rollback command and trigger, assign an owner for each step, and include a verification checklist for traffic and data integrity after recovery.'),
    ('How would you verify a fix for a bug that rarely occurs?', ['reproduce', 'regression', 'monitoring'],
     'I would capture enough context to reproduce the failure, add a regression test for the triggering case, and use monitoring to verify the rate drops after release.'),
    ('How would you design a test with realistic but private data?', ['synthetic', 'privacy', 'coverage'],
     'I would generate synthetic data with the same constraints and edge cases, check coverage of important scenarios, and avoid real identifiers to protect privacy.'),
    ('How would you prevent two users from overwriting the same update?', ['concurrency', 'version', 'conflict'],
     'I would use optimistic concurrency with a version value. If the submitted version is stale, I would report a conflict and ask the user to refresh or reconcile their edits.'),
    ('How would you investigate metrics that show a problem but logs that look normal?', ['correlation', 'time window', 'observability'],
     'I would align the affected time window and check correlation across traffic, errors and dependencies. If observability is missing, I would add targeted instrumentation to the suspected path.'),
    ('How would you prepare a handoff for a system another team will maintain?', ['documentation', 'ownership', 'runbook'],
     'I would hand over documentation on dependencies and ownership, walk through the incident runbook with the new team, and let them perform a recovery exercise.'),
    ('How would you test handling of empty, invalid, and unusually large inputs?', ['boundary', 'validation', 'error'],
     'I would test each boundary with empty and oversized input, confirm that validation returns a useful error for malformed data, and check that rejected input leaves state consistent.'),
]


SKILL_EXAMPLES = {
    "Python": "I would use with open(path, encoding='utf-8') to read the file. The context manager closes it even if an exception occurs. I would catch FileNotFoundError, PermissionError and UnicodeDecodeError separately and read large files line by line.",
    "SQL": "I would LEFT JOIN customers to orders on customer ID, GROUP BY the customer ID, and COUNT the order ID. An unmatched customer then has a count of zero.",
    "Git": "I would use git diff to review the conflict, edit the file to preserve the intended behavior, run the relevant tests, then git add the resolution and finish the merge commit.",
    "React": "I would keep the current items in state and use map to render them. I would set the key to each item's stable ID so React can preserve identity after reordering.",
    "Docker": "I would mount a named volume at the database's data directory and reuse it when replacing the container. I would create a test record and confirm it can persist across replacement.",
    "JavaScript": "I would await fetch inside a try block, check response.ok, and parse the response. In catch, I would show a clear error and reset the loading state in finally.",
    "Linux": "I would check the unit with systemctl status, inspect recent logs with journalctl -u, and verify file permissions under the same account that runs the service.",
    "Kubernetes": "I would compare the Service selector and port to the pods, inspect its endpoints, and check readiness to see whether the healthy-looking containers can actually receive traffic.",
    "REST API": "I would use POST with schema validation to create the resource and return 201 with its location. GET would return 200 for an existing resource and 404 for an unknown ID.",
    "pytest": "I would use a fixture for a temporary database, perform the operation and assert on the resulting record. The fixture would handle teardown by disposing the connection and removing the temporary database.",
    "CI/CD": "I would run each test before building a versioned artifact, deploy that artifact to staging, and keep the previous version available for rollback if production checks fail.",
    "Networking": "I would verify DNS resolution first, then try the expected port using the resolved address. A connection timeout after successful resolution points me toward routing, firewall rules or service availability.",
    "Excel": "I would normalize each date, check for duplicates using the record ID, and build a pivot table with month and category as rows and amount as the sum. I would reconcile the grand total against the source.",
    "Statistics": "I would check the sample sizes and variance, then estimate a confidence interval for the difference in means using a method suited to the sampling design.",
}

EXPERIENCED_PROMPT = " Explain what you owned and how you measured the result."
ADVANCED_PROMPT = " Include a trade-off and describe how you validated your decision."


def sample_answer(question, role):
    base = question.removesuffix(ADVANCED_PROMPT).removesuffix(EXPERIENCED_PROMPT)
    example = next((sample for prompt, _, sample in (*HR_QUESTIONS, *TECHNICAL_QUESTIONS) if prompt == base), None)
    if example:
        return example
    for skill, (prompt, _) in ASSESSMENTS.items():
        if prompt == base:
            return SKILL_EXAMPLES.get(skill)
    if base == f"Walk through a {role} project and explain how you tested a key decision.":
        return ("I owned the design of a project workflow. I used a small fixture with known outcomes to test the proposed change, "
                "then compared the result with the existing process before deciding whether to adopt it.")
    return None


def question_bank(role, style, level, difficulty, *, include_general=True):
    questions = [(question, criteria) for question, criteria, _ in HR_QUESTIONS] if style == "HR" else [
        ASSESSMENTS[skill] for skill in ROLES[role] if skill in ASSESSMENTS
    ]
    if style == "Technical":
        questions.append((f"Walk through a {role} project and explain how you tested a key decision.",
                          ["design", "test", "result"]))
        if include_general:
            questions.extend((question, criteria) for question, criteria, _ in TECHNICAL_QUESTIONS)
    for question, criteria in questions:
        if level == "Experienced":
            question += EXPERIENCED_PROMPT
        if difficulty == "Advanced":
            question += ADVANCED_PROMPT
            criteria = [*criteria, "trade-off", "validated"]
        yield question, criteria


def session_questions(role, style, level, difficulty, history):
    seen = Counter()
    for session in history:
        if plan := session.get("question_plan"):
            seen.update(question for question, _ in plan)
        else:
            seen.update(answer["question"] for answer in session["answers"])
            if session.get("question"):
                seen[session["question"]] += 1

    def ranked(questions):
        pool = list(dict(questions).items())
        shuffle(pool)
        return sorted(pool, key=lambda item: seen[item[0]])

    questions = ranked(question_bank(role, style, level, difficulty))
    count = randint(5, 6)
    if style == "HR":
        return questions[:count]
    opening, criteria = ranked(question_bank(role, style, level, difficulty, include_general=False))[0]
    return [(opening, criteria), *[item for item in questions if item[0] != opening][:count - 1]]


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
