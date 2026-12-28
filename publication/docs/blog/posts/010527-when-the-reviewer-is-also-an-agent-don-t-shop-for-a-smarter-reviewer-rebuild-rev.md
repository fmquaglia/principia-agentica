---
date: 2027-01-05
title: "When the reviewer is also an agent, don't shop for a smarter reviewer — rebuild review to emit checkable receipts, and keep the human hand only at the gates no receipt can cover."
slug: when-the-reviewer-is-also-an-agent-don-t-shop-for-a-smarter-reviewer-rebuild-rev
issue: P02
tags: [agents, featured]
author: Fabricio Q
description: "How to read this issue: four deep dives that downgrade the reviewer and upgrade the evidence — personas, swarms, replayable certificates, and the gates where a human stays."
---

# When the reviewer is also an agent, don't shop for a smarter reviewer — rebuild review to emit checkable receipts, and keep the human hand only at the gates no receipt can cover.

<div class="pa-issue">Issue P02</div>

<i>How to read this issue: four deep dives that downgrade the reviewer and upgrade the evidence — personas, swarms, replayable certificates, and the gates where a human stays.</i>

## Summary

Last week I promised to find out what goes wrong when the reviewer is also an agent. After a week of staring at the current crop, my answer is uncomfortable: usually nothing goes wrong, because the review never leaves anything behind to go wrong with. We ship review as a verdict — a score, a comment, an approving shrug — when review only compounds if it ships as an artifact: a check you can re-run, a certificate you can replay, a diff you can defend. The failure isn't the model; it's the interface. <b>So before you pay for a smarter reviewer, ask the only question that matters: what does its verdict leave on the table when it walks away?</b>

The anchors frame that question at every altitude. Addy Osmani's Agent Skills packages 26 production-grade workflows with explicit quality gates and specialist review personas for coding agents. Gemini Decision 2 turns review into measurement: fixed questions, probability outputs, 256K-token context, at \$0.10 per 1M input tokens with no output-token fees. Microsoft's Agensh pushes peer review to 1,024 agents with no central orchestrator. Open Ontologies ships derivation certificates an independent Lean checker can replay or reject. OpenAI's Beal conjecture preprint and Anthropic's Rattle show what the strongest receipts look like. And OpenShell plus NVIDIA's NOCA mark exactly where the human hand stays on the gate.

This week, we covered Open Ontologies, a Rust CLI and MCP server for OWL/RDFS reasoning, SHACL validation, satisfiability checking, and auditable ontology change planning. The part I care about most is that it separates built-in guarantees from conclusions that depend on user-supplied rules — because <i>the engine said so, trust me</i> is precisely the sentence this issue is trying to retire.

## A smarter reviewer is the wrong purchase

![Figure 1](../../assets/images/blog/010527/p02-1.png)

The instinct when an agent ships garbage is to upgrade the taste: better model, better persona, better prompt for the reviewer. I ran that play longer than I'd like to admit before I noticed my reviews weren't reproducible, so this section stings a little. What finally stopped me is [Addy Osmani's Agent Skills](https://github.com/addyosmani/agent-skills/blob/main/README.md): 26 production-grade skills spanning spec, planning, implementation, testing, review, and shipping, with specialist review personas, explicit quality gates, verification-first workflows, anti-rationalization guidance, and adapters for Claude Code, Cursor, Codex, Gemini CLI, and GitHub Copilot. Read it carefully and you'll see the real hierarchy: the personas are the packaging, the gates are the product.

That matters because a persona is a taste, and a taste doesn't replay. [Gemini Decision 2](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-decision-2/) is the counter-design: a fast multimodal model that scores text, images, audio, video, and PDFs with fixed questions and probability outputs — parallel yes/no, multiple-choice, and rubric checks across up to 256K tokens of context — built for evaluation, routing, and ranking. A fixed question with a probability is a receipt: versionable, diffable, comparable across runs and across models. And at \$0.10 per 1M input tokens with no output-token fees, checking everything instead of sampling is a pricing decision, not a budget fight.

The same pattern hides in tooling. [OpenCode 2.0](https://youtu.be/PXDLWDmqy_s?si=YWZw_0gcOBpDJuyv) adds goal mode, which iterates toward an objective while explicitly reviewing whether the work is paused, blocked, continuing, or done — under round, time, and prompt-length safeguards — plus a diff reviewer and control-center monitoring. Even the keep-going-until-done feature ships as a bounded loop with an artifact at the end, not an open-ended feeling.

<b>The Architect's Analysis:</b> The reviewer is a component; the receipt is its interface. Personas make review legible to humans. Scored checks make it legible to pipelines. You want both, but <b>only one of them survives a postmortem — and it isn't the persona</b>.

<b>The caveat:</b> A scored check is only as smart as its question, and the failures that hurt are the ones nobody thought to phrase — which is why Osmani ships anti-rationalization guidance in the first place: agents talk themselves past gates the gates can't see. A probability from a fast scorer is evidence, not proof, and check-everything still invoices you for everything. Meanwhile OpenCode's own walkthrough flags the cost of that convenience: setup, authentication, exposed endpoints, API keys, and plain bloat next to leaner tools. Cheaper review is not free review.

## Adding reviewers doesn't scale; adding checks does

![Figure 2](../../assets/images/blog/010527/p02-2.png)

Now put a swarm on it. Microsoft's [Agensh](https://github.com/microsoft/Agensh/blob/main/README.md) runs up to 1,024 agents with no central orchestrator: agents asynchronously discover and claim sub-tasks, share findings through a shared workspace and messaging layer, verify results, and merge progress. In ProgramBench evaluations, larger teams improved test-pass rates and reached comparable performance sooner, and Agensh 1.5 improved the cost- and time-performance frontier with 16-agent teams. Notice which verb carries the load: <i>verify</i> — against the shared workspace, not against each other. A thousand reviewers arguing is a committee. A thousand builders pointing at the same failing test is an audit.

Google's [Antigravity 2.0](https://youtu.be/rbchAjK72A8?si=XF206JeY5HiSss4i) runs the same lesson with more marketing: orchestrator mode delegates simpler work to more token-efficient models, swarm mode coordinates parallel agents on knowledge work like meeting notes and recurring KPI briefs, and mobile access adds monitoring, approvals, and review from your pocket. All genuinely useful — and all of it routes back to one question: delegated work approved from a phone is only as trustworthy as the artifact underneath the tap. A tap is not a review.

<b>The Takeaway:</b> At swarm scale the referee cannot be another agent in the swarm; it has to be an artifact outside it. Shared workspace as the ledger, checks as the referee, agents as the noisy parliament that populates both.

<b>The caveat:</b> ProgramBench measures test-pass rates, and tests only cover what somebody anticipated — a swarm that passes your tests at scale has also passed your blind spots at scale. The frontier numbers come from the project's own evaluations, so treat them as a data point, not a benchmark promise. And coordination cuts both ways: 1,024 agents merging progress through one workspace can merge their mistakes just as quietly, which is why the receipt — the test, the certificate, the diff — has to be independently checkable, not merely widely witnessed.

## There are three strengths of receipt; most teams ship the weakest

![Figure 3](../../assets/images/blog/010527/p02-3.png)

If the receipt is the product, know its grades. I'd rank them replay, check, prove — and this week's material conveniently includes all three.

[Open Ontologies](https://github.com/fabio-rovai/open-ontologies/blob/main/README.md) is the replay tier: it reasons over OWL/RDFS, validates SHACL, checks satisfiability, and extracts retrieval slices, producing derivation certificates that an independent Lean checker can replay, and reject if a conclusion is forged. It also supports ontology change planning, crosswalk validation, and auditable rollback. One tier up sits OpenAI's [Beal conjecture preprint](https://github.com/openai/math/tree/main/preprints/Beals-conjecture-and-primes-of-order-three-December-14-2026): a December 14, 2026 claim of a proof for a problem open for over 30 years, published with Lean statements and proofs, a computational supplement, and reproducible finite searches — the receipt is the whole submission, not the headline. The top tier is Anthropic's [Rattle](https://github.com/anthropics/rattle/blob/main/README.md), a research-preview, Rust-like dependently typed language that verifies programs from source-level contracts down to executable bytes on x86 Linux, combining a verified compiler backend, the AnTT proof assistant, and formal processor and Linux models; the examples run from verified compression to a ray tracer.

<b>The Laboratory Verdict:</b> If a receipt cannot leave the engine that produced it, it is not a receipt — it is a diary entry. Replay beats narrate. Check beats replay. Prove beats check. Start at replay this week; it's the only tier that fits a sprint.

<b>The caveat:</b> Every tier stands on a trusted base, and the material says so out loud. Rattle is explicitly not security audited or production-ready, and its proofs depend on stated assumptions and trusted components. Open Ontologies' certificates vouch only as far as the checker, the ontology, and the user-supplied rules are correct — hence the built-in-versus-rule-dependent split. And the Beal preprint is a claim with machine-checkable support, not an accepted result: verifying a 30-year-old conjecture is community work, not a weekend code review. A receipt is a chain, and the weakest link gets a vote.

## Keep the human where the receipts end

![Figure 4](../../assets/images/blog/010527/p02-4.png)

So what is left for us? [OpenShell](https://github.com/ai-openshell/openshell/blob/main/README.md), a CNCF project, draws one side of the line: a private, policy-controlled runtime for agent fleets — sandboxes, kernel-level filesystem, syscall, and network rules, credentials injected only for approved endpoints, plus gateways, SDKs, and Kubernetes support. Its sharpest idea is formal verification that flags risky policy changes for human review. NVIDIA's [NOCA](https://github.com/NVIDIA/NOCA/blob/main/README.md) draws the other: an experimental toolkit for secure computer use that separates the agent sandbox from the target machine, supports configurable planning, execution, assessment, and approvals, records actions and outcomes for inspection, and runs parallel experiments across VMs and sandboxes, with benchmarks spanning OSWorld, WebArena-Verified, MyPCBench, and WeaveBench.

The shared pattern: humans approve changes to the rules, not each output. A receipt is produced <i>inside</i> the policy, so it cannot certify the policy — the gate no receipt can cover is the gate that decides what receipts are worth. The receipt tells you the agent washed its hands. Only a human decides whether it gets the keys. Kernel rule changes, new credential scopes, first-time target machines: small diffs where damage compounds, and exactly where OpenShell routes the person.

> <b>Tip:</b> When an agent needs a new endpoint, credential, or target machine, review the diff to the policy file, not the agent's task description. The task explains itself; the policy is what it costs you.

<b>The caveat:</b> Both projects are early — NOCA calls itself experimental outright — and formal verification flagging risky changes still means somebody has to read the flag. The deeper risk is you: a human gate that approves everything is worse than no gate, because it manufactures a paper trail of false confidence. And none of these benchmarks measure judgment — OSWorld and WebArena-Verified tell you an agent can complete tasks, not that it should have.

## AI News This Week

- <b>Claude Opus 5.6 and Sonnet 5.6</b>: Anthropic ships both — Opus 5.6 aimed at complex technical work, Sonnet 5.6 the dependable, lower-cost default for high-volume tasks. ([Source](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6?utm_content=inline_link&utm_source=it&utm_medium=email&campaign=21651053&utm_term=team_admin&utm_campaign=2026_Q4_PMM_MKTG_Opus_Sonnet_56_Launch_TeamAdmin))
- <b>Gemini Helium</b>: Google's model for high-volume agentic workflows — over 40% fewer output tokens than Gemini Hydrogen with lower latency and cost. ([Source](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/))
- <b>DeepSeek-V4.1-Flash-1214</b>: a 763B-parameter open-weight model whose headline upgrade is parallel tool calling, cutting round trips and wall-clock time on long-horizon coding-agent tasks. ([Source](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214))
- <b>Muse Glimmer 1.5</b>: Meta's 30B dense multimodal model under Apache 2.0, claiming best-in-class agentic coding that runs locally on a single consumer GPU. ([Source](https://research.meta.ai/blog/muse-glimmer-1-5))
- <b>Kling 4.5 Preview</b>: up to 45 seconds of video from prompts up to 16,000 tokens, with MCP and CLI support and API access for select enterprise developers. ([Source](https://kling.ai/blog/kling45preview-is-now-live-subscribers-get-early-access))
- <b>PixVerse V7</b>: up to 60 seconds of continuous video with native audio and timing controls down to 0.1 seconds, built for brand production. ([Source](https://pixverse.ai/en/blog/pixverse-unveils-v7))

## So What? What I'd Ship.

- <b>Convert one reviewer persona into scored checks this week.</b> Take the three failure modes you keep re-catching, write them as fixed yes/no and rubric questions, and run them on every output. At Decision-2 pricing — \$0.10 per 1M input tokens, no output fees — checking everything is a rounding error. Agencies: this is how client deliverable QA stops being a hunch and becomes a checklist you can show the client.
- <b>Bound every loop that says until-done.</b> Steal OpenCode's goal-mode contract: acceptance criteria, round limits, time limits, prompt-length caps, and a human diff review for sensitive changes. An unbounded iterate-and-review loop is not diligence; it is a budget with feelings.
- <b>Move the human to the policy diff.</b> Adopt the OpenShell/NOCA split: sandbox the agent, inject credentials per approved endpoint, record actions and outcomes, and spend your scarce human attention on policy changes, credential scopes, and first-time targets. That is the gate no receipt covers, and the only place your signature still means something.

<i>Next week: who checks the checker — auditing the trusted base when the proofs, the policies, and increasingly the checkers themselves come out of a model.</i>
