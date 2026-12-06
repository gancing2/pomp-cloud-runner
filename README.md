# POMP Cloud Runner

This public repository hosts GitHub Actions workflows that run trusted build tasks for the private `gancing2/AI-Game` repository.

**No game source, artwork, or generated assets belong in this repository.** The private project is checked out only during a manually started workflow run.

## Security model

- Workflows run only through `workflow_dispatch`; there are no `pull_request`, `pull_request_target`, or public push-triggered jobs.
- The workflow checks out one fixed, trusted branch in the private repository.
- A fine-grained token is stored as an Actions secret and is never committed here.
- The token should be limited to the single private repository and **Contents: Read and write**.
- Do not add workflows that execute code supplied by untrusted pull requests while the secret is available.

## One-time setup

1. In GitHub, create a fine-grained personal access token.
2. Set **Resource owner** to `gancing2`.
3. Under **Repository access**, select **Only select repositories** and choose `AI-Game`.
4. Grant **Contents: Read and write**. Leave other permissions at their minimum/default.
5. In this repository, open **Settings → Secrets and variables → Actions → New repository secret**.
6. Name the secret `AI_GAME_TOKEN` and paste the token value.
7. Keep the token private. Never paste it into chat, an issue, a workflow file, or a commit.

## Run the first migrated task

Open **Actions → POMP Female N Step 01 — Head and Torso Preview → Run workflow**.

The workflow checks out `review/pomp-female-n-cut-preview` from the private repository, runs the existing crop/split scripts, and commits the preview output back to that same private branch.

## Cost

Standard GitHub-hosted runners used by public repositories are currently free and unlimited. This does not make private-repository Actions free; private workflows must be migrated to run on this public runner before they stop consuming the private allowance.

See [GitHub's runner documentation](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) and [billing documentation](https://docs.github.com/en/actions/concepts/billing-and-usage).

## Generated README maintenance rule

The Female N Step 02 workflow runs `scripts/tools/split_pomp_female_n_torso_waist.py`. That script **regenerates and overwrites** `previews/female-n-parts-v1/step-02-upper-lower/README.md` on every successful run, and the workflow commits the Step 02 output directory. Therefore, do not make durable documentation changes only in the generated README. Update the README template inside the Python script, then run the workflow and verify the generated README. The script preserves version snapshots, but the current README is regenerated from its template.
