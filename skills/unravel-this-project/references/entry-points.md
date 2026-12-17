# Finding entry points

An entry point is declared somewhere, because something outside the code has to know how to start it. Look for the declaration. Do not guess from file names like `main` or `index`, and do not take the list from the README.

Work through the six kinds below. Most projects have two or three of them. Write down the command you used for each kind and the count it returned.

## 1. Declared in a manifest

The package tells its installer or runner what can be started.

| Stack | Where |
|---|---|
| Node | `package.json`: `bin`, `main`, `exports`, and every line of `scripts` that starts project code |
| Python | `pyproject.toml`: `[project.scripts]`, `[project.entry-points]`; `setup.py` or `setup.cfg`: `entry_points`; any module with `if __name__ == "__main__"` |
| Go | every `package main` with a `func main`, usually under `cmd/` |
| Rust | `Cargo.toml`: `[[bin]]`, plus `src/main.rs` and `src/bin/*.rs` |
| Java, Kotlin | the main class named in the build file or the jar manifest; `@SpringBootApplication` |
| Ruby | `executables` in the gemspec, `bin/`, `exe/`, `config.ru` |
| PHP | `bin` in `composer.json`, `public/index.php`, `artisan` |

A script line such as `"start": "node dist/server.js"` points at build output. Find the source file it was built from and start there.

Loose scripts have no manifest entry at all. Find them by what makes them runnable: the executable bit (`git ls-files -s` shows mode `100755`), a shebang on line 1, or a `__main__` guard. Each one is an entry point of kind "script". Then find who runs it. If the only caller is a line in a document, that line is the trigger.

## 2. Declared to the platform

Whatever runs the code in production has its own list, and it is often longer than the manifest's.

- `Dockerfile`: `ENTRYPOINT` and `CMD`. A shell wrapper counts; read it and follow what it execs.
- `docker-compose*.yml`: each service's `command` and `entrypoint`.
- `Procfile`: one process type per line.
- Kubernetes and Helm: container `command` and `args`, `CronJob` schedules, init containers.
- Serverless config (`serverless.yml`, SAM `template.yaml`, `wrangler.toml`, function folders): each function and the event that fires it.
- `vercel.json`, `netlify.toml`, `fly.toml`, `app.yaml`: routes, crons and process groups.
- systemd units, `supervisord.conf`, `pm2` ecosystem files, crontab files checked into the repo.
- `Makefile`, `justfile`, `Taskfile.yml`: targets that start the program, as opposed to building or linting it.
- CI workflows: only the jobs that run project code on a schedule or as a deploy step. A lint job is not a flow of this project.

## 3. Registered with a framework

One process, many ways in. Each registration is an entry point. Search for the framework's own registration call, then count the matches.

- HTTP by call: `app.get(`, `router.post(`, `mux.HandleFunc(`, `r.GET(`, `Route::get(`.
- HTTP by decorator or annotation: `@app.route`, `@router.get`, `@GetMapping`, `@Controller`, `#[get(`.
- HTTP by table: Django `urls.py`, Rails `config/routes.rb`, a routes array handed to a router.
- HTTP by file path: Next.js `app/**/route.*` and `pages/api/**`, SvelteKit `+server.*`, Remix and Nuxt route folders. The file's place in the tree is the registration, so list the files.
- RPC: gRPC service registration, GraphQL resolvers attached to `Query`, `Mutation` and `Subscription`, tRPC routers.
- Sockets: `on("connection")`, message-type switch statements, channel classes.
- Subcommands of a CLI: `.command(`, `add_parser(`, `@click.command`, cobra `AddCommand`. One binary can hold twenty flows.
- UI handlers that run on the server: Gradio `.click(` and `.change(`, Streamlit callbacks, LiveView events. Each handler that does the project's work is an entry point. Handlers that only rearrange the screen go on the "Left out" line as a group, with their locations.
- Input listeners in a terminal program: `stdin.on("keypress"`, a readline `line` handler, a curses or TUI event loop. The start-up flow ends where the listener is registered, and the listener is its own flow.

Middleware and filters registered globally are not entry points. They are hops at the front of every flow in that process. Record the order they are registered in once and reuse it.

## 4. Driven by a message

- Queue and stream consumers: `subscribe(`, `consume(`, `@KafkaListener`, `@SqsListener`, `process(` on a worker queue.
- Task frameworks: Celery `@task` and `@shared_task`, Sidekiq `perform`, BullMQ `new Worker(`, Temporal workflows and activities.
- Webhooks: these are HTTP routes, but mark the sender, because nobody on the team calls them.
- Database triggers and change streams, if their handlers are in this repo.

For each consumer, find who publishes to it. If the publisher is in this repo, its flow ends with "continues in" this one. If it is not, say the trigger comes from outside.

## 5. Driven by time

- In-process schedulers: `cron.schedule(`, `@Scheduled`, `setInterval` at module level, APScheduler jobs, `tokio::time::interval` loops started at boot.
- Platform schedules from kind 2, pointed at a command or a route.

Record the schedule next to the entry point. "Every 5 minutes" explains a lot of bugs.

## 6. Firmware, apps and libraries

- Firmware: the boot function (`app_main` on ESP-IDF, `main`, `setup` and `loop` on Arduino), every task the boot function creates (`xTaskCreate`), every interrupt handler (`gpio_isr_handler_add`, vector tables), every event handler registered on an event loop, and every timer callback. Each task and each handler is its own flow. Note which ones run in interrupt context.
- Mobile and desktop apps: the application start hook, each screen or route, deep link handlers, push handlers, background tasks declared in the app manifest.
- Browser front ends: each route or page, plus global listeners set at start. A click handler is a hop inside its page's flow unless it is the only way a network call gets made, in which case give it its own flow.
- Libraries: the public surface is the set of entry points. Read it from `exports`, `__all__`, `pub` items at the crate root, or the documented API. Group by what a caller is trying to do. Do not write one flow per function. Each group is one row, and it starts at the definition of the function a caller reaches for first.
- Notebooks: each notebook is one entry point. A line number in an `.ipynb` file is a line of JSON, so give that line for the checker and name the cell in the trigger ("cell 4 of `demo/train.ipynb`"). A cell that only shells out to a script is a pointer to that script's flow.

## Proving the list

A list is complete when a second method agrees with the first.

- Count registrations with a search, then count rows in your inventory for that kind. The numbers match or you explain the difference (a route registered in a loop, a handler behind a feature flag).
- Compare the manifest and platform lists. A command the Dockerfile runs that no manifest mentions is an entry point you nearly missed.
- If the project can print its own table, use it: `rails routes`, `flask routes`, `php artisan route:list`, `python manage.py show_urls`, the program's `--help`. Only run it if it starts without credentials or network.
- Look at the top-level directories you have no entry point in. Either something there is reached from a flow you have, or it has an entry point you have not found, or it is dead. Say which.

Tests are not entry points. They are evidence: a test that drives a flow end to end tells you the hops somebody thought mattered, and it is the safest thing to run.

## What to leave out

- Build, lint, format and release tooling, unless the user asks for it.
- Vendored and generated code.
- Examples and prototypes, when the project has a real program beside them. Trace them only if asked. When a `demo/` or `examples/` folder holds the only runnable programs, as in many research repos, those are the entry points and they stay in.

Everything you leave out goes on the "Left out" line under the inventory, with a word on why, so the reader knows it exists and was not missed. That includes directories that hold no code at all.
