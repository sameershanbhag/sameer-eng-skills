# Project recon

What to read, and in what order, before you explain a project. Read the whole file once per session, then work from it.

## Order

Do not open files at random. Four passes, in this order. Each one narrows the next.

1. **Orient.** What is this and who wrote it.
2. **Stack.** What it is built with, and which versions.
3. **Shape.** How the code is arranged and where requests enter.
4. **Operate.** How it runs locally and how it ships.

Stop and explain once you can walk one request end to end. You do not need to read every file.

## Pass 1: orient

- `README*`, `docs/`, `CONTRIBUTING*`, `ARCHITECTURE*`
- `docs/adr/`, `docs/decisions/`, `rfcs/` — these carry intent, which code cannot
- The `description` field in the package manifest
- `git log --oneline -20` for what is being worked on now
- `CODEOWNERS` for who owns which part

If all of these are absent, that is the bare-repo case. Ask the user for a design doc before you build an architecture out of guesses.

## Pass 2: stack and versions

Read versions from files. Never infer them from a changelog or from what is current upstream.

| Stack | Manifest | Pinned runtime |
| --- | --- | --- |
| Node, TypeScript | `package.json`, lockfile | `engines`, `.nvmrc`, `.node-version`, `volta` |
| Python | `pyproject.toml`, `requirements*.txt`, `Pipfile` | `requires-python`, `.python-version`, `runtime.txt` |
| Go | `go.mod` | the `go` directive |
| Java, Kotlin | `pom.xml`, `build.gradle*` | compiler release, toolchain block |
| Ruby | `Gemfile`, `*.gemspec` | `.ruby-version`, Gemfile `ruby` line |
| Rust | `Cargo.toml` | `rust-toolchain.toml`, `edition` |
| PHP | `composer.json` | `require.php` |
| iOS, Android | `Package.swift`, `Podfile`, `build.gradle` | deployment target, `compileSdk` |

The lockfile is the truth about what is installed. The manifest is a range.

Datastores and infrastructure show up in dependencies before they show up in config: a Postgres driver, a Redis client, an S3 SDK, a Kafka or SQS client. Note them here, place them on the diagram later.

## Pass 3: shape

**Build the tree from tracked files only.**

```bash
git ls-files | awk -F/ '{print $1"/"$2}' | sort -u | head -60
```

`ls -R` drowns you in `node_modules`, `vendor`, `target`, `dist` and `.venv`. Tracked files are what a human wrote.

**Find the entry points.** Grep for the framework's own idiom rather than guessing at filenames:

- HTTP servers: `listen(`, `app = `, `createServer`, `ASGI`, `wsgi`, `http.ListenAndServe`
- Routes: a `routes/`, `controllers/`, `api/`, `handlers/`, `urls.py` directory, or framework decorators and annotations
- Serverless: `handler` exports named in the platform config
- CLIs: the `bin` field, `console_scripts`, `cmd/`, a `main` function
- Jobs and consumers: `cron`, `schedule`, `worker`, `consumer`, `@task`, queue subscriptions

**Follow one real request all the way through.** Pick the route the project is actually for, not the health check. Note every hop: middleware, auth, handler, service layer, data access, outbound calls. This walk becomes the Architecture section, so write down the real file names as you go.

**Find the boundaries.** Grep for outbound HTTP clients, SDK constructors and queue publishes. Anything crossing a process boundary belongs on the diagram.

## Pass 4: operate

**Local setup.** Read these before writing a single command in "Getting set up":

- `Makefile`, `justfile`, `Taskfile.yml`
- `scripts/`, `bin/`, `tools/`
- `scripts` in `package.json`, `[tool.poetry.scripts]`, `tox.ini`
- `docker-compose*.yml` — usually the fastest honest answer to "how do I get the datastores up"
- `.devcontainer/`
- `.env.example`, `.env.sample` — count the variables and say which ones have no default
- `CONTRIBUTING*` setup section

Quote the commands this repo defines. `make dev` beats a generic `npm run dev` when the Makefile exists, because the Makefile is what the team actually runs.

**Deployment.** How it ships, read from the files:

- `Dockerfile` — base image, build stages, the final `CMD`
- `k8s/`, `helm/`, `kustomize/` — replicas, resources, probes, ingress
- `*.tf`, `cdk.*`, `template.yaml`, `serverless.yml`, `pulumi.*`
- `.github/workflows/`, `.gitlab-ci.yml`, `Jenkinsfile`, `.circleci/` — the pipeline is the real deployment story: what gates a merge, what triggers a deploy, which environments exist
- Platform config: `vercel.json`, `netlify.toml`, `fly.toml`, `app.yaml`, `Procfile`, `railway.json`
- `.github/dependabot.yml`, renovate config for how dependencies are kept current

If CI deploys on a tag or a branch, say which. That is the question a newcomer asks first.

## Monorepos

Check for a workspace root before treating the repo as one project: `pnpm-workspace.yaml`, `turbo.json`, `nx.json`, `lerna.json`, `go.work`, Gradle `settings.gradle` includes, Cargo `[workspace]`.

In a monorepo, explain the workspace layout and how packages depend on each other first. Then ask which package they want explained in depth, rather than explaining all of them badly.

## Honesty rules

- A file you did not open is not evidence. Do not describe a directory you only saw in a tree listing.
- If two sources disagree, say so. A `README` that contradicts the `Dockerfile` is itself worth reporting, and the `Dockerfile` is usually right.
- Generated code, vendored code and migrations are noise unless the user asked about them. Say you skipped them.
- When you cannot find something you expected (no tests, no CI, no error handling on a path), that absence is a finding. Put it in the closing gap list.
