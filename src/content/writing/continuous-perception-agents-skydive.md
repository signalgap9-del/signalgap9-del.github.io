---
title: "Continuous-perception agents: architecture lessons from building one, four months before Skydive"
description: "A builder's comparison of continuous-perception desktop agent architectures. LivePair entered operation in August 2026 streaming rolling video segments into a split perception/action design; OpenAI shipped Skydive in December 2026 on the same input paradigm. What converged, what diverged, and what the convergences imply."
pubDate: "2026-12-29"
kind: "system-report"
evidence:
  - "LivePair implementation and operational measurements, first-party"
  - "Skydive architecture facts are second-party, cited from public reverse engineering and independent investigations; the author has not operated Skydive"
topics:
  - "Multimodal AI Agents"
  - "Computer Use"
  - "Agent Architecture"
  - "Real-Time Inference Economics"
abstract: "In August 2026 the author built and began operating LivePair, a continuous-perception agent that streams screen and audio as segmented video into a perception lane separated from the tool-using action session. In December 2026 OpenAI shipped Skydive, which replaces per-turn screenshots with continuous streaming input for computer use. This report compares the two architectures as an engineering document: why per-turn screenshots fail, the two hard problems of continuous-perception agents, where independent designs converged, and where they diverge for structural reasons. Evidence for LivePair is first-party; Skydive details are cited from public reverse engineering, and no controlled comparison is claimed."
limitations:
  - "The author has not operated Skydive; all Skydive internals described here come from cited third-party reverse engineering and OpenAI's public statements, not first-party measurement."
  - "No controlled comparison exists between the two systems. Latency and cost figures for LivePair are first-party operational measurements; figures attributed to Skydive or clone investigations are third-party and were measured under different hardware and load."
  - "LivePair does not perform input injection (mouse/keyboard control). The comparison covers the perception and agent-loop architecture, not the computer-control actuation surface."
references:
  - title: "Meet Skydive, OpenAI"
    url: "https://openai.com/index/meet-skydive/"
  - title: "OpenSkydive: findings from a one-day investigation into what a faithful local clone would have to build"
    url: "https://github.com/andy1245-rgb/openskydive"
  - title: "Skydive reverse engineering: static analysis of the macOS companion app"
    url: "https://github.com/aezizhu/skydive-reverse-engineering"
  - title: "How live computer use works, openskydive.ai"
    url: "https://openskydive.ai/how-it-works/"
  - title: "Architecting a real-time multimodal agent SaaS (companion system report)"
    url: "https://signalgap9-del.github.io/writing/multimodal-agent-architecture.html"
  - title: "LivePair product surface"
    url: "https://livepairai.com"
---

In August 2026 I put a system into operation that watches a user's screen and listens to their audio continuously, interprets the stream as video, and acts through its own tools when it judges action is warranted. In December 2026, OpenAI shipped Skydive, a computer-use interface whose central architectural move is the same one mine was built on: the screen arrives at the model as continuous streaming input, not as screenshots requested one turn at a time.

This is not a claim of parity. OpenAI's execution is superior in the dimensions that are hard for them and impossible for me: custom-trained speed models, a rebuilt streaming inference stack, full-duplex voice, and OS-level input injection. What is worth writing down is different. Two independent efforts, one solo with commodity APIs and one inside the best-funded lab on earth, arrived at the same structural decisions. Convergent evolution in engineering is evidence: when independent designs converge, the convergences are usually structural necessities rather than taste. This post is a teardown of what those necessities are, written from the side that had to learn them by measuring production cost.

## 1. Why the screenshot loop dies

The pre-Skydive generation of computer-use agents worked in turns: capture a screenshot, send it to the model, receive an action, execute, capture the next screenshot. OpenAI's own launch material describes replacing exactly this loop, and the independent OpenSkydive investigation measured why. On ordinary hardware under load, a harness that re-asks for a screenshot per step through a cloud call costs on the order of 2.3 seconds per step, while a locally-gated streaming loop runs the same tick in tens of milliseconds. The gap is not the model. It is the harness.

This was the first thing production cost taught me, months earlier, from the other direction. My system is not a computer controller; it is an assistive agent that observes and acts through its own tool surface. But the input math is identical. If your perception cadence is one inference call per turn, your latency floor is one cloud round trip per turn, and nothing downstream of that decision can fix it. Continuous perception is not a feature you add to a turn-based agent. It is a different input contract, and adopting it forces the rest of the architecture.

## 2. Hard problem one: input economics

Once you accept continuous input you face the problem turn-based systems never have: video is unbounded and your inference budget is not. A naive continuous design either samples so sparsely that it misses the events it exists to catch, or pays for inference at a rate no product survives. Every continuous-perception design is, at its core, a particular answer to this economics problem.

The OpenSkydive investigation documented the clone-side answer: gate frames locally with tiled change detection before paying for a decision, skipping the majority of ticks at negligible cost while missing zero significant changes in their test segments. My system's answer, constrained by commodity video-native APIs rather than a custom client, is structural rather than pixel-level: the stream is segmented into rolling windows (short fixed-length audio/video segments, a bounded window of the most recent ones) at 2 frames per second, so that each inference call carries a bounded, known cost and the window slides continuously. Context never grows without limit because it structurally cannot; the window is the memory budget.

The measurable consequence of getting this right or wrong is the entire business. Segment length, frame rate, and provider routing are the levers, and tuning them against measured cost rather than vibes took the system from $12 to $8 per session-hour at equal perceived responsiveness. I suspect every team building in this paradigm converges on some version of the same lesson: in continuous perception, cost engineering is not an operations afterthought. It is the design.

## 3. Hard problem two: action authority

The second hard problem is less discussed. A continuous-perception agent is always interpreting, and some of what it interprets will warrant action. If the same inference stream that interprets also actuates, two failure modes appear. Actuation latency degrades perception, because the model is busy acting while the world continues streaming. Worse, interpretation errors become action errors with no seam at which to check them.

The structural answer is to separate the lanes. In LivePair, a perception lane interprets the continuous stream, and a separate agent session owns tools, memory, and user-facing actions. The lanes communicate, but authority over actuation lives in exactly one place. The action session holds a per-session lease, a scoped grant of authority that expires, so that nothing acts on stale context. Memory is persistent structured cognition rather than a growing transcript: the system carries forward what it has concluded, not everything it has seen, which is the only arrangement that keeps both the context window and the cost bounded over long sessions.

Skydive faces the same seam and answers it differently because its actuation surface is different. Its commands travel as a compact command DSL over a WebRTC data channel and are parsed and executed locally by the client, per the reverse-engineering write-ups. The model never touches the OS directly; it emits structured commands into a narrow execution grammar. That is the same architectural instinct, separating interpretation from actuation with an explicit contract, implemented at OpenAI's layer of the stack instead of mine.

## 4. What the reverse engineering shows

Since OpenAI has published no architecture paper, the public understanding of Skydive comes from static analysis of the macOS client and independent investigations, all cited in the references. The picture they assemble: the client captures screen video with ScreenCaptureKit and microphone audio as Opus, streams both over WebRTC to server-side speed-optimized models, and receives back speech plus structured commands on the data channel, which the client parses and executes through CGEvent input injection while maintaining task state locally.

Two details matter for anyone building in this space. First, frames stream into a running model rather than being re-requested: the model sees the screen continuously, including while its own actions are executing, which is what makes interruption and mid-task correction natural. Second, per the livestream analysis, the team describes rebuilding the inference stack, the client, and the model pipeline together because, in their words, if any one of them is slow the entire system is slow. Continuous perception is a whole-system property. You cannot bolt it onto any single layer.

## 5. Where the designs converged

Independent designs converging is the evidentiary core of this post, so it is worth listing the convergences precisely:

1. **Streaming input replaces per-turn capture.** Both systems treat the screen as a continuous video stream. This is the paradigm itself.
2. **Interpretation and actuation are separated by an explicit contract.** Split lanes in my system, a command DSL in theirs. The seam exists in both because the failure modes demand it.
3. **The harness, not the model, is the bottleneck.** OpenAI rebuilt every layer for exactly this reason; the clone investigation measured the same conclusion from outside; my cost measurements say it again from production.
4. **Input cost is engineered structurally, not by spending more.** Local frame gating on the clone side, segmented rolling windows on mine, custom speed models on theirs. Three different mechanisms answering one economics problem.

When a solo operator with commodity APIs and OpenAI's computer-use team arrive at the same structure, the reasonable conclusion is that these are not stylistic choices. They are what the physics of the problem require.

## 6. Where they diverge, and why

The divergences are just as instructive, because they trace to context rather than competence:

- **Actuation surface.** Skydive injects input events into the OS; the user watches it click and type. LivePair acts through its own tools and never touches the user's input devices. This is a product decision with architectural consequences: input injection demands pixel-precision targeting (the clone investigation's findings on enumerated targets versus free coordinates are worth reading), while a tool-owning agent instead has to solve scoped authority, which is why the lease and lane design exists.
- **Custom models versus commodity APIs.** OpenAI trains speed variants of its frontier family; I route across providers and measure. The honest consequence: my economics problem is harder because I cannot tune the model, so the harness carries more of the load. Conversely, a commodity-API architecture is portable across providers, which matters when one degrades.
- **Multi-tenant operation.** Skydive is a first-party desktop client with one user per machine. LivePair is a multi-tenant SaaS, which means tenant-isolated retrieval, per-session billing correctness, and deployment gates are first-order problems for me and nonexistent for them. Lock-free micro-USD billing ledgers and idempotent payment reconciliation are unglamorous, but they are the difference between a demo and a product strangers pay for.

## 7. Open problems

Neither system, nor anything else public, has solved what I consider the deep problems of the paradigm:

1. **Initiative.** Deciding when to act without being asked is the entire point of a continuous-perception assistant, and there is no accepted evaluation for it. Acting too often is noise; too rarely and the perception was decorative. I have strong opinions and weak measurements here, which is the honest state of the art.
2. **Uncertainty surfacing.** A continuously acting agent needs a way to communicate confidence that users actually read. Nobody has shipped a good answer.
3. **Local gating quality.** Clone-side evidence says tiled change detection beats perceptual hashing for frame gating. My segmentation approach sidesteps per-frame gating entirely, at the cost of paying for some inference a tighter gate would skip. The right answer is probably both mechanisms layered, and I have not built it yet.

## 8. What I take from the convergence

The practical lesson of the last four months, validated from an unexpected direction in December, is that the durable asset in this paradigm is not the model. Models are replaceable, and mine routes across providers for exactly that reason. The durable asset is the harness: the input economics, the authority seams, the measurement infrastructure that tells you whether a change helped. OpenAI's rebuild of every layer is the same thesis executed with infinite resources.

For builders outside the labs, this is the encouraging reading. The barriers in continuous perception are architectural understanding and measurement discipline, not capital. The systems problem is genuinely hard, and it is genuinely open.

---

*LivePair architecture, billing, and deployment-gate details are in the [companion system report](https://signalgap9-del.github.io/writing/multimodal-agent-architecture.html). Skydive internals are second-party citations as noted in the frontmatter; corrections welcome.*
