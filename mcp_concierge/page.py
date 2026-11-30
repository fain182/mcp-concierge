import base64
import tomllib
from collections.abc import Sequence
from html import escape
from importlib.resources import files
from string import Template

_RESOURCES = files("mcp_concierge")
_TEXTS = tomllib.loads(_RESOURCES.joinpath("texts.toml").read_text(encoding="utf-8"))


class _Screenshots:
    """Turns `{screenshot:file.webp}` in a step into that image from the client's folder, embedded in the page."""

    def __init__(self, folder) -> None:
        self._folder = folder

    def __format__(self, file: str) -> str:
        data = base64.b64encode(self._folder.joinpath(file).read_bytes()).decode()
        return f'<img class="screenshot" src="data:image/webp;base64,{data}" alt="">'


def _load_client(toml) -> dict:
    client = tomllib.loads(toml.read_text(encoding="utf-8"))
    stem = toml.name.removesuffix(".toml")
    logo = _RESOURCES.joinpath("clients", stem + ".svg")
    client["logo"] = logo.read_text(encoding="utf-8").strip() if logo.is_file() else ""
    client["screenshots"] = _Screenshots(_RESOURCES.joinpath("clients", stem))
    return client


_CLIENTS = tuple(
    _load_client(f)
    for f in sorted(_RESOURCES.joinpath("clients").iterdir(), key=lambda f: f.name)
    if f.name.endswith(".toml")
) + ({**_TEXTS["other"], "logo": "", "screenshots": None},)

_TEMPLATE = Template("""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<meta name="referrer" content="no-referrer">
<title>$title</title>
<style>
  :root { --text: #1f2328; --muted: #59636e; --bg-soft: #f6f8fa; --border: #d1d9e0; --accent: #c15f3c; }
  body { margin: 0; background: #fff; color: var(--text); font: 17px/1.55 system-ui, sans-serif; }
  main { max-width: 38rem; margin: 0 auto; padding: 2rem 1rem 3rem; }
  h1 { font-size: 1.6rem; margin: 0 0 .5rem; }
  p.intro { color: var(--muted); margin-top: 0; }
  .card { border: 1px solid var(--border); border-radius: 12px; padding: 1.1rem 1.25rem; margin-top: 1rem; }
  .card > :first-child, .card section > :first-child { margin-top: 0; }
  .card > :last-child { margin-bottom: 0; }
  .card-title { font-weight: 600; margin: 0 0 .75rem; }
  ol { padding-left: 1.3rem; margin: 0; }
  li { margin: 0 0 .9rem; }
  a { color: var(--accent); }
  a.install { display: inline-block; padding: .3rem .9rem; border-radius: 6px; background: var(--accent); color: #fff; font-weight: 600; text-decoration: none; }
  button { font: inherit; padding: .5rem 1rem; border: 0; border-radius: 6px; background: var(--accent); color: #fff; cursor: pointer; }
  .url { display: flex; gap: .5rem; margin: .5rem 0; }
  .url input { flex: 1; min-width: 0; font: 14px ui-monospace, monospace; padding: .5rem; border: 1px solid var(--border); border-radius: 6px; background: var(--bg-soft); }
  .choice { display: flex; flex-wrap: wrap; gap: .5rem; }
  .choice button { display: inline-flex; align-items: center; gap: .45rem; background: var(--bg-soft); color: var(--text); border: 1px solid var(--border); }
  .choice svg { width: 1.1em; height: 1.1em; fill: currentColor; }
  .choice button[aria-pressed="true"] { background: var(--accent); color: #fff; border-color: var(--accent); }
  .screenshot { display: block; max-width: 100%; height: auto; margin-top: .6rem; border: 1px solid var(--border); border-radius: 8px; }
  .note { color: var(--muted); font-size: .9rem; }
  .examples { padding-left: 1.3rem; margin: 0; }
  .examples li { margin: .4rem 0; }
  #try { background: var(--bg-soft); border-color: var(--bg-soft); }
</style>
</head>
<body>
<main data-name="$name">
  <h1>$title</h1>
  <p class="intro">$intro</p>

  <div class="card">
    <p class="card-title">$choose</p>
    <div class="choice" role="group">
$buttons
    </div>
  </div>
  <div class="card" id="steps" hidden>
$sections
    <button id="done" type="button">$done</button>
  </div>
  <div class="card" id="try" hidden>
$try_it
  </div>
</main>
<script>
  const url = location.href.split("#")[0];
  document.querySelectorAll(".url").forEach((box) => {
    const field = box.querySelector("input");
    field.value = url;
    box.querySelector("button").addEventListener("click", async (e) => {
      field.select();
      let copied = true;
      try { await navigator.clipboard.writeText(url); } catch { copied = document.execCommand("copy"); }
      if (copied) e.target.textContent = "$copied";
    });
  });
  const name = document.querySelector("main").dataset.name;
  document.querySelectorAll("a.install").forEach((a) => {
    a.href = a.dataset.template.replace("{name}", encodeURIComponent(name)).replace("{url}", encodeURIComponent(url));
  });
  const done = document.getElementById("done");
  const steps = document.getElementById("steps");
  const buttons = document.querySelectorAll(".choice button");
  buttons.forEach((b) => b.addEventListener("click", () => {
    buttons.forEach((other) => {
      other.setAttribute("aria-pressed", other === b);
      document.getElementById(other.dataset.client).hidden = other !== b;
    });
    steps.hidden = false;
  }));
  done.addEventListener("click", () => {
    done.hidden = true;
    document.getElementById("try").hidden = false;
  });
</script>
</body>
</html>
""")


class SetupPage:
    """The page a person sees when they open an MCP server's URL in a browser."""

    def __init__(self, server_name: str, examples: Sequence[str] = (), *, oauth: bool = False) -> None:
        if isinstance(examples, str):
            raise TypeError("examples must be a sequence of strings, not a single string")
        self._name = escape(server_name)
        self._examples = tuple(escape(e) for e in examples)
        self._oauth = oauth

    def render(self) -> bytes:
        return _TEMPLATE.substitute(
            name=self._name,
            title=_TEXTS["title"].format(name=self._name),
            intro=_TEXTS["intro"],
            copied=_TEXTS["copied"],
            choose=_TEXTS["choose"],
            buttons="\n".join(
                f'    <button type="button" data-client="client-{i}" aria-pressed="false">{c["logo"]}{c["name"]}</button>'
                for i, c in enumerate(_CLIENTS)
            ),
            sections="\n".join(self._render_section(i, c) for i, c in enumerate(_CLIENTS)),
            done=_TEXTS["done"],
            try_it=self._render_try_it(),
        ).encode()

    def _render_section(self, i: int, client: dict) -> str:
        install = (
            f'<a class="install" data-template="{escape(client["install_url"])}" target="_blank" rel="noopener">{client["install_label"]}</a>'
            if "install_url" in client
            else ""
        )
        copy = f'<span class="url"><input readonly><button type="button">{_TEXTS["copy"]}</button></span>'
        auth = client["auth"]["oauth" if self._oauth else "none"].format(name=self._name)
        steps = "\n".join(
            f"      <li>{p.format(name=self._name, install=install, copy=copy, auth=auth, screenshot=client['screenshots'])}</li>" for p in client["steps"]
        )
        note = (
            f'\n    <p class="note">{client["note"]} {_TEXTS["verified"].format(date=client["verified"].isoformat())}</p>'
            if "verified" in client
            else ""
        )
        return f"""  <section id="client-{i}" hidden>
    <ol>
{steps}
    </ol>{note}
  </section>"""

    def _render_try_it(self) -> str:
        if not self._examples:
            return f"    <p class=\"card-title\">{_TEXTS['try_it'].format(name=self._name)}</p>"
        items = "\n".join(f"      <li>{e}</li>" for e in self._examples)
        return f"""    <p class="card-title">{_TEXTS["try_examples"]}</p>
    <ul class="examples">
{items}
    </ul>"""
