# Construction projects

| Project | Current release | Production notes |
| --- | --- | --- |
| [Backyard Pool](backyard%20pool/README.md) | Concrete Boat V2, 3:50.27, 1080 ? 1920 at 30 fps | [Final edit and render guide](backyard%20pool/v2/README.md) |

The [shared Blender engine](../blender/engine/README.md) provides cameras, motion, materials, equipment, rendering, captions and encoding. Each project owns its story, scene geometry, timing, sound and delivery choices.

## Start another episode

1. Create `projects/<name>/blender/episode.json` and `projects/<name>/blender/shots/`. Follow the [manifest example and shot contract](../blender/engine/README.md#start-another-project).
2. Keep scripts, design references and technical sources in the project's `docs/` folder. Store project-specific audio and models in `blender/assets/` with their provenance.
3. Give each engineering decision a visible problem, an action and a result. Record what carries into the next shot. See the [construction explainer skill](../.agents/skills/construction-explainer/SKILL.md) for the review process.
4. Use the repository's `blender/render_project.py` launcher with the project directory and shot ID. Review a continuous low-resolution edit before full production. Check transitions, moving effects, spoken cues, captions and sound.
5. Assemble the edit with the shared editorial helpers. Define the project's own audio, timing checks and output names. The pool's pilot mapping and valve-click checks belong to that edit alone.

## Preserve production files

Project-relative `work/` holds scenes, previews and frame sequences. Project-relative `output/` holds assembled deliverables. Both are ignored by Git. Copy them separately when migrating a project or archiving an edit. Keep revisions in separate folders so a preview cannot replace master frames.
