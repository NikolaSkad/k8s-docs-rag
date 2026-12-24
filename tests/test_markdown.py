from rag.markdown import page_url, parse_page

PAGE = """---
title: Pods
---
<!-- overview -->
A {{< glossary_tooltip text="node" term_id="node" >}} runs [Pods](/docs/pods/).

## Usage {#how-to-use}

{{< note >}}
Read this.
{{< /note >}}

```yaml
## not a heading
```

### Restart policy

It restarts.

## {{% heading "whatsnext" %}}

* Links
"""


def test_page_url() -> None:
    assert page_url("concepts/pods/probes.md") == "https://kubernetes.io/docs/concepts/pods/probes/"
    assert page_url("concepts/pods/_index.md") == "https://kubernetes.io/docs/concepts/pods/"


def test_parse_page() -> None:
    intro, usage, restart = parse_page("concepts/pods/_index.md", PAGE)

    assert intro.text == "A node runs Pods."
    assert intro.heading == ""
    assert usage.url.endswith("/pods/#how-to-use")
    assert "Note:\nRead this." in usage.text
    assert "## not a heading" in usage.text
    assert restart.heading == "Usage > Restart policy"
    assert restart.url.endswith("#restart-policy")
