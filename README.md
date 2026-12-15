# POMP Cloud Runner

This public repository hosts GitHub Actions workflows that run trusted character-production tasks for `gancing2/AI-Game`.

**Character production data** (assets, masks, coordinates, drafts, previews and acceptance records) lives on `subfeature/2d-game/character`. The shared editor source lives separately on `AI-Game` branch `tooling/character-editor` at `tools/pomp/cloud-editor/`. Character-processing workflows read and write the character branch; the editor-validation task checks out the tooling branch read-only. No POMP workflow should write to `test/neck-boundary-color-map` or a review branch.

## Workflows

| Workflow | Purpose | Output |
|---|---|---|
| [Step 01 — Head and Torso](.github/workflows/pomp-female-n-step01.yml) | Rebuild the crop and split head/torso only | Step 01 version, manifest, preview and Dashboard |
| [Step 02 — Upper and Lower Body](.github/workflows/pomp-female-n-step02.yml) | Run the waist split only | Step 02 version, manifest, preview and Dashboard |
| [Step 03 — Right Arm Split](.github/workflows/pomp-female-n-step03.yml) | Run right-arm A/B ownership split only | Step 03 version, manifest, preview and Dashboard |
| [Independent C Review](.github/workflows/pomp-female-n-c-review.yml) | Process the separate transparent C candidate | C-only, A/B-only, A/B/C previews and report |
| [Validate 2D Game Feature Hierarchy](.github/workflows/pomp-character-validate.yml) | Check parent and child OpenSpecs, Character Python tooling, locked master, contact sheets, Dashboard and 3D-to-2D Godot Web export | Character previews and 3D-to-2D Web build artifact |
| [Manual Validation and Web Build](.github/workflows/ai-game-manual-validation-build.yml) | Manually validate OpenSpec or Godot Web; also typecheck and production-build the shared Character Editor on `tooling/character-editor` | Validation/build result; optional Godot Web artifact |
| [Direct Branch Merge](.github/workflows/ai-game-direct-branch-merge.yml) | Merge approved source branches into target branches with real `--no-ff` merge commits; stop on conflicts or rejected pushes | Updated target branches and a run summary |
| [Fetch Adventure Hollow Assets](.github/workflows/assets-fetch-adventure-hollow.yml) | Fetch an approved public itch.io asset pack through the itch.io download flow, safely extract it, inspect original PNGs and generate a contact sheet/README | Original ZIP, raw files, image manifest and previews committed to the requested AI-Game branch |

The combined validation workflow validates the 2D Game parent OpenSpec, the 3D-to-2D child OpenSpec/Web export, and the Character OpenSpec/Python/Dashboard independently. The Adventure Hollow asset-fetch workflow is started by a narrowly scoped request JSON under `dispatch/asset-fetch-requests/`; it checks out the allow-listed AI-Game target branch with `AI_GAME_TOKEN`, downloads from the declared public source page, and commits the untouched source files plus generated inspection previews back to that branch. The Manual Validation and Web Build workflow supports `character-editor`: it checks out `tooling/character-editor`, uses Node 22, runs the source-escape check, TypeScript typecheck and Next.js production build. It can be started manually from Actions or by committing a narrowly scoped `editor-only-*.json` request under `dispatch/validation-requests/`. The Direct Branch Merge workflow starts when a new JSON request is committed under `dispatch/merge-requests/`; it checks out the private repository with `AI_GAME_TOKEN` and performs real Git merges without PRs, rebases, or force pushes. The left-arm C editor save now commits the PNG to the Character branch and then pushes a narrowly scoped request under `dispatch/left-arm-preview-requests/`, which automatically starts the left-arm preview Runner. The workflow rebuilds the C-only and C→A→B composite previews and updates the stage README. Character-processing workflows check out `subfeature/2d-game/character`, generate their own stage outputs, refresh the manifest-driven root README, and push generated character data back to that character branch.

## Security model

- Segmentation workflows use `workflow_dispatch`; editor validation can use `workflow_dispatch` or a narrowly scoped push to `dispatch/validation-requests/editor-only-*.json`; direct branch merges are started by a narrowly scoped push to `dispatch/merge-requests/*.json`.
- The private project is checked out using the `AI_GAME_TOKEN` Actions secret.
- The token must be limited to `gancing2/AI-Game` with **Contents: Read and write**.
- Never commit tokens or execute untrusted pull-request code while the secret is available.

## Setup

1. Create a fine-grained token owned by `gancing2`.
2. Grant access only to `AI-Game` and **Contents: Read and write**.
3. Store it in this repository as `AI_GAME_TOKEN`.
4. The Vercel editor requires a `GITHUB_TOKEN` with permission to update `AI-Game` contents and dispatch these runner workflows.

## Generated documentation

The Character Feature root `README.md` is generated by `scripts/tools/build_character_dashboard.py` from Step 01/02/03 manifests and the C review report. Stage-specific README files are generated by their respective processing scripts. Durable documentation changes must update the generator/template and then run the corresponding workflow; do not rely on manual edits to generated output.


## AI-Game skeletal preview deployment

The workflow [AI-Game — Deploy 2D Skeletal Preview to Vercel](.github/workflows/ai-game-2d-skeletal-vercel-deploy.yml) runs from the narrowly scoped request at `dispatch/vercel-deploy-requests/ai-game-2d-skeletal.json`. It checks that the requested commit belongs to `experiment/2d-skeletal-prototype`, then posts to the Vercel Deploy Hook. Configure these Actions secrets in **this runner repository**:

- `AI_GAME_TOKEN`: existing fine-grained token with read access to `gancing2/AI-Game`.
- `VERCEL_DEPLOY_HOOK_URL`: the same Deploy Hook URL configured for the `experiment/2d-skeletal-prototype` Vercel project. Secrets are repository-scoped, so a value saved only in `AI-Game` is not available to this runner.
