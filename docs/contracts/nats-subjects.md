# NATS subjects (versioned)

Pattern: `<domain>.<entity>.<action>.<version>` ; events use JetStream stream `EVENTS`.
All messages: `event_id`, `correlation_id`, `schema_version`, `retry_policy`.

## Streams
- `EVENTS` — durable domain events (subjects `events.*.*.*.v1`)
- `JOBS` — background work (research, parsing, embedding)
- `COMMANDS` — agent orchestration commands

## Request/reply (NATS Core, synchronous — agent → orchestrator)
- `agent.candidate.profile.analyze.v1`
- `agent.resume.intelligence.parse.v1`
- `agent.education.intelligence.analyze.v1`
- `agent.skills.intelligence.assess.v1`
- `agent.project.intelligence.analyze.v1`
- `agent.company.research.v1`
- `agent.job.role.intelligence.v1`
- `agent.industry.intelligence.v1`
- `agent.technical.knowledge.research.v1`
- `agent.interview.pattern.research.v1`
- `agent.interview.strategy.generate.v1`
- `agent.question.architect.generate.v1`
- `agent.adaptive.question.generate.v1`
- `agent.difficulty.calibration.v1`
- `agent.interview.orchestrate.v1`
- `agent.ai.interviewer.converse.v1`
- `agent.conversation.intelligence.analyze.v1`
- `agent.answer.evaluate.v1`
- `agent.performance.intelligence.analyze.v1`
- `agent.career.coach.advise.v1`

## Event subjects (JetStream, async)
- `events.user.registered.v1`
- `events.profile.completed.v1`
- `events.resume.uploaded.v1`
- `events.resume.parsed.v1`
- `events.education.analyzed.v1`
- `events.skills.assessed.v1`
- `events.projects.analyzed.v1`
- `events.company.research.completed.v1`
- `agent.research.job.role.completed.v1`
- `agent.research.industry.completed.v1`
- `agent.research.technical.completed.v1`
- `agent.research.interview.patterns.completed.v1`
- `agent.strategy.generated.v1`
- `agent.questions.generated.v1`
- `agent.adaptive.question.v1`
- `agent.difficulty.calibrated.v1`
- `agent.interview.started.v1`
- `agent.interview.question.asked.v1`
- `agent.interview.answer.received.v1`
- `agent.interview.followup.generated.v1`
- `agent.interview.calibrated.v1`
- `agent.interview.completed.v1`
- `agent.answer.evaluated.v1`
- `agent.evaluation.performance.analyzed.v1`
- `agent.career.coach.advice.ready.v1`
- `events.interview.performance.improved.v1`

## Job subjects (JetStream `JOBS`)
- `jobs.resume.parse.v1`
- `jobs.company.research.v1`
- `jobs.document.embed.v1`
- `jobs.vector.index.update.v1`
- `jobs.research.pipe.v1`

## DLQ
- `dlq.<original-subject>` — poison messages after max retries.

## Schema Versioning
- Major version increments for breaking changes (e.g., `v1` → `v2`)
- Minor versions for additive fields (backward compatible)
- All consumers must handle unknown fields gracefully
- Deprecation policy: v1 support for 12 months after v2 release
