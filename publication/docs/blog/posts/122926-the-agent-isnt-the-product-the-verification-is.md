---
date: 2026-12-29
title: "The agent isn't the product. The verification is."
slug: the-agent-isnt-the-product-the-verification-is--p01
tags: [agents, verification, production, featured]
author: "Fabricio Q"
description: >-
  Principia Agéntica P01: why the valuable part of an AI agent is the loop that checks its
  work. Rustify replays recorded behavior to verify Rust ports, Cinetic Studio ships export
  checks with its motion-design skill, and Jeveration draws 512px images in about half a second
  on a laptop. Plus AI news and what I'd ship this week.
draft: false
---


# The agent isn't the product. The verification is.

<div class="pa-issue">Issue P01</div>

![A plumb line hanging still beside a half-built wall, a gold weight at its tip just above a thin baseline](../../assets/images/blog/122926/R01S1.png)

*Three tools, one idea: an agent you can't check is a demo. Read the caveats first if you're short on time.*

Every week someone shows me an agent that writes the code, cuts the video, draws the picture.

Almost nobody shows me the part that tells you whether it got it right.

We keep treating that part as an afterthought, and I think we have it backwards. Generation got cheap. Checking didn't.

So where does the value actually live now?

<!-- more -->

## Summary {: style="clear:both;" }

This week's thesis: **the agent isn't the product; the verification is.** The model that writes your Rust port or your launch film is becoming a commodity you rent by the token. The loop around it is not: what gets recorded, what gets replayed, what gets measured, and who signs off at the end. That loop is the part you own, and it's the reason anyone should trust the output.

Three projects made the case for me. [Rustify](https://github.com/erkamyaman/rustify) records what your app does, lets Claude Code write a Rust version in a separate checkout, then replays the same inputs and sends the differences back. [Cinetic Studio](https://github.com/Leonxlnx/cinetic) gives a coding agent a motion-design skill, and it ships an export review and an eval script next to the creative direction. And [Jeveration](https://github.com/Carol-lyh/Jeveration) draws a whole 512×512 image in one forward pass, about half a second each on a MacBook. That last one sounds like a different story. It isn't: when a draft costs half a second, the bottleneck moves to judging the drafts.

On our side, this issue is itself the experiment. This is the first post from the Principia pipeline: I curate public links that I found valuable, interesting or amusing by hand into a pool, an agent shortlists and drafts in my register, and nothing goes out until I've read it and put my own verdict in. Building it taught me the thesis before I wrote it. Specifying the drafting step was the easy part. The design work went into everything around it: a voice guide the agent must follow, a rule that every claim carries a link or a number, and a human review gate that nothing skips.

## Rustify: the replay is the real product {: style="clear:both;" }

Erkam Yaman wrote one line in the [Rustify README](https://github.com/erkamyaman/rustify) that I'd frame and hang over every migration team's desk:

> "I wanted an answer to a question I kept asking after a rewrite compiled. Would it still give users the same results?"

Compiling is not the finish line. Every one of us has shipped something that compiled.

Here's how the loop works. You point Rustify (v0.4.1, Apple Silicon only for now, MIT) at a Python, JavaScript, TypeScript, Go, Java or Ruby project and give it the command you normally run. It **records** what the original does. It hands Claude Code a **fresh copy** of the repo, without uncommitted files or installed dependencies, and a task: write a standalone Rust binary. Then it builds that binary and **replays the same inputs**. Wrong output from a command, wrong status from a route: the diff goes back to the agent. Compiler errors go back too. Up to two more attempts, and then a human decides. Cutover is manual.

Think of it as a court transcript. The original app testifies once, on the record. The port gets cross-examined against that transcript, line by line.

The receipts are the honest kind. In the README's own [results table](https://github.com/erkamyaman/rustify#results):

- **Python:** 1,000 recorded + 211 generated cases, all matched. A *deliberately broken* port failed, which is the test that the test works.
- **JavaScript:** 1,000 recorded + 25 generated. Three cases failed until the adapter preserved `NaN`. Then all 1,025 matched.
- **Go:** 154 generated cases, zero recorded. All matched, but the Rust version benchmarked slower, so Rust Anything left it switched off.

That `NaN` line is my favorite thing I read all week. It's the bug a human reviewer skims past at 6 p.m. on a Friday, and a replay catches it for nothing.

And the Go row is the quiet hero. Same outputs, slower binary, so: don't switch. Most of the work a good harness does is saying no.

![A mirror on a baseline: a simple shape on the left and its reflection on the right, a gold thread linking matching points](../../assets/images/blog/122926/R01S2.png)

> **The Architect's Analysis:** Look at where the intelligence actually sits. Claude Code is replaceable; Rustify even lets you pick your coding tool. The recorder, the isolated checkout, the replay, the diff-as-feedback and the benchmark gate are not. That's the product. The model is a contractor you hire per job.

**The caveat:** A replay only proves the cases you replayed, and the README says so twice: "A match only covers the cases you run." Edge cases your recorded workload never touched are still out there: the malformed input, the locale bug, the 3 a.m. timezone. And the agent runs with your permissions, so it can reach files outside the copy and run up charges. Recorded inputs are a floor for confidence, not a ceiling.

## Cinetic Studio: an agent that makes the film and then checks the export {: style="clear:both;" }

Motion design is the last place I expected a verification story. It's taste work. You watch it and you know.

[Cinetic v3](https://github.com/Leonxlnx/cinetic) (MIT, around 12.3k GitHub stars as of 2026-12-24) is a motion-design skill for coding agents, with plugins for Codex and Claude Code. Give it a brief ("a 20-second feature film for our translator", "explain why we don't see a solar eclipse every month, without sound") and the agent writes the script, animates the artwork, cuts to music and checks the export. Default delivery: 1920 × 1080 at 60 fps. You get the film **and the code to change it**. The README's own demo: change `ink = "Cobalt"` to `ink = "Coral"`, render one frame, check the palette.

What caught my eye isn't the eight compositing effects or the offline catalog of 70 music selections. It's the boring tooling around them:

- a **pace check** (`tempo.py`) that finds where the edit drags;
- a **script review** (`review.py --plan`) that prints JSON about when each line becomes readable, with no movie, encoder or network required;
- side-by-side playback to compare two moments;
- and for contributors, `python evals/studio.py`, which tests an isolated copy of the skill: compositor, lettering, audio comparisons, encoding and export review.

The film is the output. The checklist is what makes it repeatable.

![A film strip on a baseline curling into a short checklist, each frame matched by a small gold tick](../../assets/images/blog/122926/R01S3.png)

> **The Takeaway:** If you build skills for agents, ship the checks in the same folder as the instructions. A skill that says "make it good" is a prompt. A skill that comes with `review.py` and an eval run is a process. It's the same jump Rustify makes for code.

**The caveat:** The tools don't pretend to be the judge, and I respect that. The [tools reference](https://github.com/Leonxlnx/cinetic/blob/main/skills/cinetic-studio/references/tools.md) says it outright: "No score here can establish quality." The checks catch mechanical failures (pace, legibility windows, encoding). Whether the film *lands* is still a human watching it. Rendering is local, so you need Python 3.10+, FFmpeg and a pile of dependencies, and music licensing is per recording and on you. And every one of those checks is built for a single brief in one sitting; nobody has shown me it working on a series of fifty films yet.

## Jeveration: when bigger stopped being better, again {: style="clear:both;" }

If you read the [OptiPFair series](https://principia-agentica.io/blog/2025/12/15/the-optipfair-series-1-forging-the-future-with-small-models--an-architectural-analysis-with-pere-martra/), you know my bias: I'm suspicious of "just add more steps" as an architecture.

Diffusion models start from noise and refine it, 20, 30, 50 passes, each one a full trip through the network. [Jeveration](https://github.com/Carol-lyh/Jeveration) ([paper](https://arxiv.org/abs/2611.24738)) does something else. A frozen vision-language model (Qwen3.5-4B backbone) returns the whole 512 × 512 image **as one joint decision, in a single forward pass**. Each region of the image gets its own prediction, and they share a state so the regions agree with each other. The authors report **78 ms** per text-to-image request on one NVIDIA H200, and one checkpoint also does image-to-image and dense prediction (depth, segmentation, surface normals).

Data-center numbers don't impress me much. What I care about is the laptop.

Joe Maddalone [ran the MLX port on a MacBook M3 Pro with 36 GB of RAM](https://youtu.be/mEXkbVbr64k): **20 images in 11 seconds**, averaging just over half a second per 512px image. His [demo repo](https://github.com/joemaddalone/jeveration-mlx) pulls about 4 GB of 4-bit weights (6.2 GB for 8-bit) and runs a local web app. No cloud GPU, no render queue, no per-image bill.

Here's the turn, and it's why this belongs in a verification issue. When a draft costs half a second, you stop asking the model for *the* image. You ask for twenty and you pick. Generation stops being the expensive step. Judgment becomes the expensive step.

Cheap drafts don't remove the reviewer. They make the reviewer the whole job.

![A single straight gold arrow passing once through a small block on a baseline, beside a faint stack of looping arcs it does not need](../../assets/images/blog/122926/R01S4.png)

> **The Laboratory Verdict:** I ran it on my own machine — an M5 Max, 128 GB. The model loads in 1.5 s; the first image takes about 3 s while MLX compiles, then it settles at 0.1–0.2 s per 512×512 image, quicker than the M3 Pro port I'd read about. Natural prompts come out coherent and genuinely pretty. So I asked it for our house editorial style — three colours, one subject, a baseline rule, no text — and it handed me abstract blue blocks with invented letters. The efficient design beats the brute-force loop for a whole class of jobs, but this is a draft machine, not an illustrator. Cheap generation, deliberate verification; for the final hero image you still want a model that follows the brief.

**The caveat:** Single-pass doesn't mean less total compute. Maddalone says it himself: one pass can still be a huge amount of work; it just isn't repeated. 512 × 512 is small, the dense-prediction mode was trained on indoor scenes (NYUv2), and in his words it's "a research result," not "a drop-in replacement for today's image generators." Use it for thumbnails and drafts, not for the final hero image.

## AI News This Week {: style="clear:both;" }

- **OpenPost**: open-source social scheduling (AGPL-3.0, ~1.3k stars) with built-in image/video editors, hosted or self-hosted, drivable from an API, SDK, CLI, **MCP and n8n**. The interesting one for agencies. ([Source](https://github.com/getopenpost/openpost))
- **WorldBind**: one video model from Johns Hopkins and Adobe for 4D composition: camera, objects and time edited in the same scene, trained on roughly 330k ordinary monocular videos, with an LLM agent that can author the scene in Blender. ([Source](https://worldbind.github.io/))
- **PoCoRA**: one image or Gaussian-splat model in, animated 3D avatar out, in a portable `.gvrm` file (glTF/VRM 1.0 + splats + SPZ compression) that runs across Unity, Unreal, Blender and three.js; free for commercial use. ([Source](https://gvrm.dev/pocora))
- **360°-JEPA**: latent prediction for panoramic images: one representation serving segmentation, pose, detection, depth, surface normals and image restoration on 360° scenes. ([Source](https://deepcybo-physai.github.io/360-JEPA/))
- **Comfy Tatami**: five Apache-2.0 LoRAs that turn a texture photo into PBR maps (basecolor, normal, height, roughness, AO), trained on 3,543 Quixel Megascans + 2,869 MatSynth materials. ([Source](https://huggingface.co/Comfy-Org/Comfy-Tatami))
- **Humanoit**: an MIT-licensed 3D character editor that runs locally in the browser on Three.js (sculpting, hair, garments, cloth, animation, GLB/OBJ export); ~7.6k stars. ([Source](https://github.com/azakhary/humanoit))

## So What? What I'd Ship. {: style="clear:both;" }

- **Builders: put a behavior-replay harness around your migration agent before you trust it.** You don't need Rustify to steal the pattern. Record 1,000 real inputs and outputs from the old system, run the agent in an isolated checkout, replay, diff, and feed the diff back. Include one deliberately broken version so you know the harness can fail. Budget the week for the harness, not the prompt. My rule: no replay, no merge.
- **Agencies: look at OpenPost as a tool you can host and resell.** Self-hosted scheduling with MCP and n8n hooks means your agents can draft and queue posts for clients on infrastructure you control, with a human approving the queue. Read the AGPL-3.0 terms with whoever handles your contracts before you build a paid service on it; that license has teeth when you offer the software over a network.
- **Everyone: local single-pass for cheap drafts, cloud for the final.** Generate twenty rough thumbnails locally for the cost of electricity, pick with your own eyes, then spend real GPU money on the one that survived. Same move as the other two: cheap generation, deliberate verification.

> **Tip:** Before you ask "which model?", ask "what would prove it worked?" If you can't answer the second question, the first doesn't matter yet.

*Next week I want to check what goes wrong when the reviewer is also an agent, and think about where and when we still want a human hand on the gate.*
