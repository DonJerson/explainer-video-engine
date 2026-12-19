---
name: construction-explainer
description: Plan, animate, review, or resume Blender construction explainers in this repository. Use for engineering storytelling, shot continuity, reusable construction actions, and render QA. Skip unrelated Blender work and general DIY advice.
---

# Construction explainer

Aim for the moment when the viewer predicts the solution and gets to watch it work. They should finish able to explain the build in order, why each major component exists, and what could happen without it.

Match the requested scope. For a critique, inspect the cut and report findings. For a resume, preserve the edit and completed frames. For a remake, keep the previous master available for comparison. Read [production notes](references/production.md) for this repository's Blender pipeline, pool example, and known failure modes.

## Direct the story

- Start with a question the finished structure can answer visually. Show a surprising consequence, pause before the payoff, then build toward it.
- Give each consequential decision its own scene, even if the camera never cuts. Show the problem, give the audience time to guess, show the intervention, then linger on evidence that it worked. Compress repeated work after showing one complete operation.
- Ask why this part, why here, and why now. Make hidden prerequisites visible before covering them. If a promised explanation comes later, establish a memorable object or color and return to it.
- Let humor follow cause and effect. A recurring witness can react to a failure, anticipate a fix, or deliver a callback. Leave room for the reaction. Keep the mechanical action readable.
- Time a scratch narration against moving footage. Let the viewer see the referenced object when it is named. Protect pauses for prediction, tool contact, reveals and punchlines. If a fixed runtime crowds out essential steps, narrow the episode or suggest a split.
- Verify engineering claims with appropriate technical sources. Identify assumptions and site-specific choices. Distinguish a conceptual demonstration from instructions someone could safely execute.

## Plan each handoff

Use a compact record per decision. Reuse the project's existing shot format where possible.

| Field | What to capture |
|---|---|
| Question | What can the viewer infer from the visible problem? |
| Incoming state | Installed parts, positions, materials, water levels, lighting and camera anchor |
| Action | Actor or tool, contact, movement, material change and visible consequence |
| Timing | Spoken cue, sound event, reaction, and time to inspect the result |
| Proof | Which frame or motion shows why it worked? |
| Outgoing state | What persists, what changed, and what leads the eye into the next shot? |

Keep orientation, object identity and dimensions stable. Match the last pose to the next opening pose. Mark elapsed time, test models and alternate outcomes explicitly. For a failure replay, reuse the camera and load conditions and change only the mechanism under test.

## Build for reuse

Separate episode content from reusable actions. Keep narration, cue names, shot order and timing in episode data. Give actions parameters for geometry, materials, tool paths, timing and deterministic seeds as needed. Return the changed state and useful attachment points. Extract a shared helper when another shot needs the same behavior. Avoid building an entire framework for one scene.

## Review economically

Use the main session for coordination. Prefer local scripts for counts, frame checks and encoding. When delegation is authorized, keep briefs narrow and use at most two concurrent specialists by default on a limited budget. Spend deeper reasoning on ambiguous engineering, story structure or difficult defects. Seek a fresh review of the rendered cut when available. Avoid duplicated reviews and routine high-effort monitoring.

Review the continuous low-resolution edit before a costly final render when producing a new cut. Watch muted for physical cause and effect, then with sound for timing. Ask whether a newcomer could explain the sequence without reading the script. Inspect consecutive frames around motion, loops and cuts. Report timestamps, the visible issue, its effect on understanding and the smallest useful fix. Distinguish sampled frames, measured audio, listening and continuous playback in the handoff.
