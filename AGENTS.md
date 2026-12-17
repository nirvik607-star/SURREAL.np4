# Session protocol

Check branch, working tree and upstream before editing. Preserve other work. Start with README.md. Treat its next-chat prompt as a proposed task, subject to the creator's latest instructions. Read only relevant brief sections and files. If a pasted prompt is older than the repo, reconcile the difference before acting.

## At a phase boundary

When completing a phase, reaching a blocker or wrapping up a session, write the handoff before replying, without waiting for a separate request. Keep related small iterations together. Skip unchanged handoffs and empty commits.

1. Replace stale README status (target 180 words total). Separate verified outcomes from proposals, rejected attempts and pending approvals. Link evidence or a tested revision. Update the active brief only for changed decisions. Keep exact wording where it matters. Leave history in Git.
2. Replace the single **Next chat** block with a self-contained prompt (target 90 words). Write it for a fresh agent. Name the goal, minimum reading, first action, key constraint and why, missing inputs, verification and stopping point. State what to skip. Never turn a proposal into approval. Avoid transcripts, logs and repeated summaries.
3. Check the staged diff and latest upstream. Never overwrite a newer handoff. This repo is public. Exclude private media, names, paths, usage exports and secrets. Commit scoped updates, verify authorized pushes and report the branch, revision and any gaps.
4. Return the same prompt ready to paste, or link directly to the verified block. If unpublished, give the prompt inline and identify local-only changes. This prepares a fresh chat without launching one.
