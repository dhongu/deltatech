#!/usr/bin/env python3
"""Decide WHICH addons get tested and on HOW MANY parallel jobs.

Rules:

* pull_request / push -> only the addons touched by the diff, plus their
  transitive reverse dependents (a change in `deltatech` can break anything
  that depends on it). A change in a repo-root or dotdir file falls back to a
  full run.
* workflow_dispatch without input, or no usable base commit -> the whole repo.
* workflow_dispatch with `modules` -> exactly that list (no reverse expansion:
  a manual run is targeted by definition).

Files that cannot change what the tests exercise (documentation, Apps Store
presentation, translations) are dropped from the diff before any decision is
made: a `readme/DESCRIPTION.md` no longer drags the addon and all of its
reverse dependents into the test matrix.

The selection is then split into shards by functional family. The split is not
only about parallelism: each family drags in its own Odoo core stack, so a
`website` shard installs website+sale but not mrp or pos. Roughly half of a
full run is spent installing modules, so keeping the stacks apart is what
actually shortens the job.

Writes to $GITHUB_OUTPUT:
    run_tests  true/false (false = nothing to test, the test job is skipped)
    full       true/false (true = whole repo; only then do we upload coverage)
    matrix     JSON for `strategy.matrix`

This runs in a plain `ubuntu-latest` job, NOT inside the OCA container: git
calls from inside the container could not resolve the base commit, so the old
inline version silently fell back to a full run on every single build.
"""

import ast
import json
import os
import subprocess
import sys

# Maximum addons per shard. Bigger families are cut into `name-1`, `name-2`, ...
# Do not lower this lightly: every shard pays the full fixed cost (container
# boot, addon install, test db init) of roughly 2.5 minutes, so many small
# shards buy wall-clock time with a lot of runner minutes.
MAX_PER_SHARD = 30

# Files that cannot change what the tests exercise: documentation, Apps Store
# presentation, translations. They are dropped from the diff BEFORE anything
# else, so they trigger neither addon selection nor the full-run rules below
# (a root `README.md` used to force a full run on its own).
#
# `i18n/` is deliberate: tests run in English with translations not loaded, so
# a `.po`/`.pot` cannot change a test result.
NEUTRAL_SUFFIXES = (".md", ".rst")
NEUTRAL_PATH_PARTS = ("/readme/", "/screenshots/", "/static/description/", "/i18n/")
# Tooling scripts at the repo root (generators, sync helpers) never run under the
# tests either, so they are neutral too. `static/description/index.html` is
# already covered by NEUTRAL_PATH_PARTS.
NEUTRAL_PREFIXES = ("scripts/",)
# Folders at the root of an addon that hold only Apps Store material: the
# manifest `images` key may point to `<addon>/images/main_screenshot.png`, and
# Odoo never loads anything from there at runtime. Matched on the second path
# component only, so `static/src/images/` (used by code) stays relevant.
NEUTRAL_ADDON_DIRS = ("images",)
# Repo-root configuration files read only by linters, editors, Codecov or the
# copier template, never by `oca_init_test_database` / `oca_run_tests`. Without
# this list a root file falls under the repo-root rule below and forces a full
# run: bumping the pre-commit hooks (deltatech#3790) ran all 14 shards for
# nothing. Exact paths, not prefixes. `.gitattributes` is left out on purpose,
# since it can change how files are checked out.
NEUTRAL_ROOT_FILES = frozenset(
    {
        ".pre-commit-config.yaml",
        ".ruff.toml",
        ".flake8",
        ".pylintrc",
        ".pylintrc-mandatory",
        ".isort.cfg",
        ".eslintrc.yml",
        ".prettierrc.yml",
        ".editorconfig",
        ".copier-answers.yml",
        ".codecov.yml",
        ".gitignore",
        ".travis.yml",
    }
)

# Manifest keys that change neither what gets installed nor what the tests run: a
# version bump with its HISTORY entry, a new Apps Store image, a repriced module or a
# discount campaign (`price` + `full_price`) touch the manifest but not the behaviour of the addon. If ONLY these keys differ,
# the manifest is treated as a neutral file. Any other key (`depends`, `data`,
# `assets`, `excludes`, hooks, `installable`...) or a new / unreadable manifest
# keeps the usual rule: the addon goes into the tests.
# The version is included on purpose: the tests install fresh databases, so they do
# not run migrations; a script under `migrations/` is a non-neutral file anyway.
MANIFEST_METADATA_KEYS = frozenset(
    {
        "name",
        "summary",
        "description",
        "version",
        "images",
        "price",
        "full_price",
        "currency",
        "author",
        "maintainers",
        "website",
        "support",
        "category",
        "development_status",
        "live_test_url",
        "license",
    }
)

# Root files that can affect every addon: filtering makes no sense for them.
INFRA_PREFIXES = (
    ".github/",
    "requirements.txt",
    "test-requirements.txt",
    "setup/",
)


def load_manifests():
    """Return {addon_name: manifest_dict} for the installable addons at the repo root."""
    manifests = {}
    for entry in sorted(os.listdir(".")):
        path = os.path.join(entry, "__manifest__.py")
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as handle:
            try:
                manifest = ast.literal_eval(handle.read())
            except (SyntaxError, ValueError) as err:
                # An unreadable manifest must not silently shrink the test
                # selection: report it and treat the addon as dependency-less.
                print(f"::warning file={path}::unreadable manifest: {err}", file=sys.stderr)
                manifest = {}
        # A not-installable addon (`installable: False`) is invisible to manifestoo
        # and cannot be installed: selecting it fails the whole shard with
        # "not found in addons path". Leave it out, as if it did not exist.
        if isinstance(manifest, dict) and not manifest.get("installable", True):
            print(f"{entry}: not installable, left out of the test selection.")
            continue
        manifests[entry] = manifest
    return manifests


def reverse_dependents(manifests, seeds):
    """Transitive closure of dependents: what `seeds` could break."""
    dependents = {name: set() for name in manifests}
    for name, manifest in manifests.items():
        for dep in manifest.get("depends", []):
            if dep in dependents:
                dependents[dep].add(name)

    selected = set(seeds)
    queue = list(seeds)
    while queue:
        current = queue.pop()
        for child in dependents.get(current, ()):
            if child not in selected:
                selected.add(child)
                queue.append(child)
    return selected


def group_of(name):
    """Functional family of an addon. New addons are placed automatically by prefix.

    Order matters: `deltatech_website_sale_*` is a website addon, not a sale one,
    so the website prefix has to be tested first.
    """
    # Prefixes are written WITHOUT a trailing underscore so that the bare addon
    # (`deltatech_mrp`, `deltatech_account`) lands in its own family too.
    families = (
        ("website", ("deltatech_website",)),
        ("pos", ("deltatech_pos",)),
        ("mrp", ("deltatech_mrp",)),
        ("account", ("deltatech_account", "deltatech_invoice", "deltatech_ledger")),
        ("purchase", ("deltatech_purchase", "deltatech_fast_purchase")),
        ("sale", ("deltatech_sale", "deltatech_saleorder", "deltatech_fast_sale")),
        ("stock", ("deltatech_stock", "deltatech_picking", "deltatech_warehouse", "deltatech_product")),
    )
    for family, prefixes in families:
        if name.startswith(prefixes):
            return family
    return "misc"


def build_matrix(modules, manifests=None):
    """Split the addons into shards: group by family, then cut at MAX_PER_SHARD.

    With `manifests`, the split is then corrected by `colocate_preinstalled`, so
    that no addon is already installed when its shard's database is initialised.
    """
    groups = {}
    for name in sorted(modules):
        groups.setdefault(group_of(name), []).append(name)

    shards = []
    # Stable order, so job names do not dance from one run to the next.
    for group in sorted(groups):
        members = groups[group]
        # BALANCED cut, not greedy fill: 31 addons give 16+15, not 30+1. A shard
        # with a single addon pays the whole fixed cost for almost no work.
        count = -(-len(members) // MAX_PER_SHARD)  # ceil
        chunks = [members[index::count] for index in range(count)]
        for index, chunk in enumerate(chunks, start=1):
            shard_name = group if len(chunks) == 1 else f"{group}-{index}"
            shards.append({"name": shard_name, "modules": ",".join(chunk)})
    if manifests is not None:
        shards = colocate_preinstalled(manifests, shards)
    return shards


def repo_dependencies(manifests, modules):
    """Transitive dependencies of `modules` that are addons of this repo."""
    found = set()
    queue = list(modules)
    while queue:
        current = queue.pop()
        for dep in manifests.get(current, {}).get("depends", []):
            if dep in manifests and dep not in found:
                found.add(dep)
                queue.append(dep)
    return found


def preinstalled(manifests, members):
    """Addons of the shard that `oca_init_test_database` already installs.

    The init step installs the dependencies of the shard's addons, without the
    addons themselves. An addon of this repo sitting in another shard (the
    `intermediary`) is therefore installed at init together with everything it
    needs, and if it needs an addon of this shard, that one is installed too.
    `oca_run_tests` then runs `-i` on an already installed addon, which does
    nothing: its tests never run and nobody notices, because the job is green.

    Returns {preinstalled_addon: [intermediaries depending directly on it]}.
    """
    intermediaries = repo_dependencies(manifests, members) - members
    caught = members & repo_dependencies(manifests, intermediaries)
    return {
        name: sorted(i for i in intermediaries if name in manifests[i].get("depends", []))
        for name in sorted(caught)
    }


def excludes_conflict(manifests, module, members):
    """True if `module` and any addon of `members` exclude each other (`excludes` key)."""
    excluded = set(manifests.get(module, {}).get("excludes", []))
    return any(
        other in excluded or module in manifests.get(other, {}).get("excludes", []) for other in members
    )


def colocate_preinstalled(manifests, shards):
    """Move preinstalled addons (see `preinstalled`) next to the intermediary pulling them in.

    With the addon in the intermediary's shard, both are installed by the test
    step, so its tests run. In the shard it left, the addon becomes an ordinary
    dependency installed at init, which is correct.

    Real case (full run of 13.10.2026): `deltatech_partner_generic` sat in
    `misc-3`, but `deltatech_expenses`, in another shard and required by
    `deltatech_expenses_hr_expense`, installed it at init: 0 tests run.

    One addon is moved at a time, then everything is re-evaluated, because a
    move can solve or create other cases. If the intermediary is in no shard
    (targeted manual run), it joins the addon's shard: its tests run on top, but
    the requested addon's tests are no longer lost.

    A move that would put addons excluding each other (`excludes` key) in the
    same database is not made: the addon stays put, with a warning.
    """
    members = {shard["name"]: set(shard["modules"].split(",")) for shard in shards}
    stuck = set()
    for _iteration in range(len(manifests) + 1):
        move = None
        for name in sorted(members):
            caught = preinstalled(manifests, members[name])
            # Only addons with a direct intermediary; the others are solved once
            # the addon of the shard that pulls them in has been moved.
            caught = {module: vias for module, vias in caught.items() if vias and module not in stuck}
            if caught:
                module = min(caught)
                move = (name, module, caught[module][0])
                break
        if move is None:
            break
        source, module, via = move
        target = next((name for name in sorted(members) if via in members[name]), None)
        incoming, host = (via, source) if target is None else (module, target)
        if excludes_conflict(manifests, incoming, members[host]):
            print(f"::warning::{module}: installed at init through {via}, but {incoming} cannot join {host} (`excludes`).")
            stuck.add(module)
            continue
        if target is None:
            print(f"::notice::{module}: installed at init through {via}; {via} joins shard {source}.")
            members[source].add(via)
        else:
            print(f"{module}: moved from {source} to {target} (installed at init through {via}).")
            members[source].discard(module)
            members[target].add(module)
    else:
        print("::warning::The shard split did not stabilise; some addons may run without tests.")

    return [
        {"name": shard["name"], "modules": ",".join(sorted(members[shard["name"]]))}
        for shard in shards
        if members[shard["name"]]
    ]


def usable(sha):
    if not sha or set(sha) == {"0"}:
        return False
    return subprocess.run(["git", "cat-file", "-e", f"{sha}^{{commit}}"]).returncode == 0


def target_tip(head_sha):
    """First parent of `head_sha` when it is a merge commit, else None.

    On a pull request the checked-out HEAD is the merge of the PR into the target branch, and
    its first parent is the current tip of that branch. The `base.sha` of the event is the base
    as it was when the PR was opened: if the target moved since, `base.sha..HEAD` also lists
    what other people changed (even under `.github/`), which forced a full run for a PR that
    touches one addon.
    """
    if subprocess.run(["git", "rev-parse", "-q", "--verify", f"{head_sha}^2"], capture_output=True).returncode != 0:
        return None
    result = subprocess.run(["git", "rev-parse", f"{head_sha}^1"], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def is_neutral(path):
    """True for files that cannot change a test outcome.

    Documentation (`readme/`, `*.md`, `*.rst`), presentation material
    (`static/description/`, `screenshots/`, `<addon>/images/`) and translations (`i18n/`). Without
    the filter, a `readme/DESCRIPTION.md` on a base addon pulls every reverse
    dependent into the matrix, and a root-level `*.md` forces a full run.
    """
    if path.endswith(NEUTRAL_SUFFIXES):
        return True
    if path in NEUTRAL_ROOT_FILES:
        return True
    if path.startswith(NEUTRAL_PREFIXES):
        return True
    parts = path.split("/")
    if len(parts) > 2 and parts[1] in NEUTRAL_ADDON_DIRS:
        return True
    probe = "/" + path
    return any(part in probe for part in NEUTRAL_PATH_PARTS)


def read_manifest_at(sha, path):
    """The manifest `path` as it was at commit `sha`; None if missing or unreadable."""
    result = subprocess.run(["git", "show", f"{sha}:{path}"], capture_output=True, text=True)
    if result.returncode != 0:
        return None
    try:
        manifest = ast.literal_eval(result.stdout)
    except (SyntaxError, ValueError):
        return None
    return manifest if isinstance(manifest, dict) else None


def is_metadata_only_manifest_change(path, base_sha, head_sha):
    """True if between `base` and `head` the manifest differs only in MANIFEST_METADATA_KEYS."""
    if not path.endswith("/__manifest__.py") or path.count("/") != 1:
        return False
    before = read_manifest_at(base_sha, path)
    after = read_manifest_at(head_sha, path)
    if before is None or after is None:
        return False
    keys = (set(before) | set(after)) - MANIFEST_METADATA_KEYS
    return all(before.get(key) == after.get(key) for key in keys)


def changed_addons(manifests, base_sha, head_sha):
    """Addons touched by the diff, or None when infrastructure changed."""
    diff = subprocess.run(
        ["git", "diff", "--name-only", base_sha, head_sha],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()

    touched = set()
    neutral = 0
    for path in diff:
        # Neutral files first: otherwise a root `README.md` or a `.md` under
        # `.github/` would read as an infrastructure change and force a full run.
        if is_neutral(path) or is_metadata_only_manifest_change(path, base_sha, head_sha):
            neutral += 1
            continue
        if path.startswith(INFRA_PREFIXES):
            print(f"Infrastructure file changed ({path}) -> full run.")
            return None
        top = path.split("/", 1)[0]
        if top == path:
            print(f"Repo-root file changed ({path}) -> full run.")
            return None
        # Deleted addons have no manifest left; there is nothing to test.
        if top in manifests:
            touched.add(top)
    if neutral:
        print(f"{neutral} documentation/translation/manifest-metadata file(s) ignored for selection.")
    return touched


def emit(run_tests, full, shards):
    lines = [
        f"run_tests={'true' if run_tests else 'false'}",
        f"full={'true' if full else 'false'}",
        f"matrix={json.dumps({'include': shards})}",
    ]
    for line in lines:
        print(line)
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")


def select(manifests):
    """Return (selected_addons, full) for the current event."""
    event = os.environ.get("EVENT_NAME", "")
    requested = os.environ.get("INPUT_MODULES", "").strip()
    base_sha = os.environ.get("BASE_SHA", "")
    head_sha = os.environ.get("HEAD_SHA", "") or "HEAD"

    if requested:
        # Targeted manual run: exactly what was asked for, no reverse expansion.
        selection = {name.strip() for name in requested.split(",") if name.strip()}
        unknown = selection - set(manifests)
        if unknown:
            print(f"::error::Addons not found in this repo: {', '.join(sorted(unknown))}")
            sys.exit(1)
        return selection, False

    if event not in ("pull_request", "push"):
        print(f"Event {event!r} -> full run.")
        return set(manifests), True
    if not usable(base_sha):
        print(f"Base commit {base_sha!r} not available -> full run.")
        return set(manifests), True
    if event == "pull_request":
        # Diff against the current tip of the target branch, not the stale base of the event.
        base_sha = target_tip(head_sha) or base_sha

    touched = changed_addons(manifests, base_sha, head_sha)
    if touched is None:
        return set(manifests), True

    selection = reverse_dependents(manifests, touched)
    print(f"Touched addons: {', '.join(sorted(touched)) or '(none)'}")
    extra = selection - touched
    if extra:
        print(f"Reverse dependents added: {', '.join(sorted(extra))}")
    if len(selection) == len(manifests):
        print("Every addon is affected -> full run.")
        return selection, True
    return selection, False


def main():
    manifests = load_manifests()
    selection, full = select(manifests)

    shards = build_matrix(selection, manifests)
    if not shards:
        # Only non-addon content changed (docs, images outside any addon).
        print("No addon affected, nothing to test.")
        emit(False, full, [])
        return 0

    print(f"{len(selection)} addons in {len(shards)} shards:")
    for shard in shards:
        print(f"  {shard['name']}: {len(shard['modules'].split(','))} addons")
    emit(True, full, shards)
    return 0


if __name__ == "__main__":
    sys.exit(main())
