(function () {
  "use strict";
  var raw = document.getElementById("page-data").textContent.trim();
  // Opened the template itself? Say what to open instead. The placeholder is split in two
  // so `content view` doesn't replace this check when it fills in the data.
  if (raw === "__PAGE" + "_DATA__") {
    document.querySelector("main").textContent =
      "This is the viewer template, with no data in it. Run `uv run content view --target perplexity` " +
      "and open viewer/perplexity/index.html, or run `uv run content review --target perplexity`.";
    return;
  }
  var data = JSON.parse(raw);
  var company = data.display_name;
  var patterns = data.patterns || [];
  var PAGE = 100;
  var shown = PAGE;
  var idFilter = null;

  function el(tag, props, children) {
    var node = document.createElement(tag);
    Object.keys(props || {}).forEach(function (k) {
      if (k === "text") node.textContent = props[k];
      else if (k === "className") node.className = props[k];
      else node.setAttribute(k, props[k]);
    });
    (children || []).forEach(function (c) { if (c) node.appendChild(c); });
    return node;
  }

  // Only real web links become clickable. Everything else is shown as plain text.
  function sourceLink(url) {
    if (!/^https:\/\//.test(url)) return el("span", { text: url });
    var label = url.replace(/^https:\/\/[^/]+/, "") || url;
    return el("a", { href: url, target: "_blank", rel: "noopener noreferrer", text: label, title: url });
  }

  function formatNumber(n) { return Number(n).toLocaleString("en-GB"); }
  function plural(n, one, many) { return formatNumber(n) + " " + (Number(n) === 1 ? one : many); }

  // Plain names for the values in the data files. The files keep their own values.
  var SURFACE_LABELS = {
    docs: "Docs", help: "Help Center", pricing: "Pricing", blog: "Blog", brand: "Brand pages",
    changelog: "Changelog", "web-app": "Web app", "ios-app": "iOS app", comet: "Comet", email: "Email"
  };
  var CATEGORY_LABELS = {
    "capitalization": "Capital letters",
    "spelling or spacing": "Spelling or spacing",
    "retired name": "Retired names still in use",
    "avoided term": "Words to avoid",
    "other variant": "Other variants",
    "same message, different words": "Same message, different words"
  };
  var STATUS_LABELS = { use: "Use", avoid: "Avoid", deprecated: "Retired" };
  var TERM_STATUS_LABELS = { question: "Open question", consistent: "Consistent", "too few to tell": "Too few to tell" };
  function label(map, value) { return map[value] || value; }
  // A recommendation is the reviewer's, so it's never shown as the company's own rule.
  var BASIS_LABELS = {
    published: "Published by " + company,
    observed: "Seen in " + company + "'s public text",
    recommendation: "Reviewer's suggestion"
  };

  if (data.notice) {
    document.getElementById("notice").textContent = data.notice;
    document.getElementById("notice").hidden = false;
  }

  // Review mode: served by `content review`, which saves edits to the files in data/.
  function save(path, body) {
    return fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Content-Review": "1" },
      body: JSON.stringify(body)
    }).then(function (r) {
      return r.json().then(function (j) {
        if (!r.ok) throw new Error(j.error || ("Save failed (" + r.status + ")"));
        return j;
      });
    });
  }
  if (data.editable) {
    document.getElementById("review-note").hidden = false;
    document.getElementById("tab-app-strings").hidden = false;
    document.getElementById("tab-proposals").hidden = false;
    document.getElementById("tab-precision").hidden = false;
    // The review column goes straight after the term, so it's on screen without scrolling.
    var head = document.getElementById("term-head");
    head.insertBefore(el("th", { scope: "col", text: "Your review" }), head.children[1]);
    document.getElementById("source-toggle").hidden = false;
  }

  // Tabs
  var tabs = Array.prototype.slice.call(document.querySelectorAll('[role="tab"]:not([hidden])'));
  // About, Evals and Source data open from the foot of the page, so no tab is selected then.
  var footLinks = Array.prototype.slice.call(document.querySelectorAll(".site-foot a[data-goto]"));
  function showView(name) {
    tabs.forEach(function (t) {
      var on = t.id === "tab-" + name;
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute("aria-controls")).hidden = !on;
    });
    // One tab always stays reachable from the keyboard.
    if (!tabs.some(function (t) { return t.tabIndex === 0; })) tabs[0].tabIndex = 0;
    footLinks.forEach(function (link) {
      var on = link.getAttribute("data-goto") === name;
      if (on) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
      document.getElementById("panel-" + link.getAttribute("data-goto")).hidden = !on;
    });
  }
  function selectTab(tab) {
    showView(tab.id.replace("tab-", ""));
    tab.focus();
  }
  function openView(name) {
    var tab = document.getElementById("tab-" + name);
    if (tab) { selectTab(tab); return; }
    showView(name);
    document.getElementById("panel-" + name).focus({ preventScroll: true });
  }
  tabs.forEach(function (tab, i) {
    tab.addEventListener("click", function () { selectTab(tab); });
    tab.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") selectTab(tabs[(i + 1) % tabs.length]);
      if (e.key === "ArrowLeft") selectTab(tabs[(i - 1 + tabs.length) % tabs.length]);
    });
  });

  // Links that open another view, at a pattern when they name one.
  document.querySelectorAll("a[data-goto], a[data-pattern]").forEach(function (link) {
    link.addEventListener("click", function (e) {
      e.preventDefault();
      var id = link.getAttribute("data-pattern");
      openView(id ? "patterns" : link.getAttribute("data-goto"));
      if (!id) { window.scrollTo(0, 0); return; }
      // The filter could be hiding the pattern.
      document.getElementById("patterns-all").click();
      document.getElementById("pattern-" + id).scrollIntoView();
    });
  });

  // What the glossary or the patterns say about a flagged string's term or pattern, so a
  // person can judge it without leaving the page. A term marked "use" is here because the check
  // flags another way of writing it, such as other capital letters.
  function precisionContext(r) {
    var name = r.standard_id.replace(/^(glossary|pattern):/, "");
    if (r.standard_id.indexOf("pattern:") === 0) {
      var pattern = patterns.filter(function (p) { return p.pattern_id === name; })[0];
      return pattern
        ? [el("div", { className: "meta", text: "Suggested string" }), el("div", { text: pattern.shared_wording })]
        : [];
    }
    var g = data.glossary.filter(function (e) { return e.term === name; })[0];
    if (!g) return [el("div", { className: "meta", text: "Not in the glossary." })];
    var lines = [el("div", {}, [el("span", { className: "chip", text: label(STATUS_LABELS, g.status) })])];
    if (g.status === "use") {
      lines.push(el("div", { text: "Write " + "'" + g.term + "'. The check flags other ways of writing it." }));
    } else {
      lines.push(el("div", { text: g.use_instead ? "Use instead: " + g.use_instead : "No replacement word." }));
      if (g.reason) lines.push(el("div", { text: "Because " + g.reason.replace(/\.+$/, "") + "." }));
    }
    if (g.definition) lines.push(el("div", { className: "meta", text: g.definition }));
    return lines;
  }

  // Precision sample (review mode only). Each mark saves straight away.
  function renderPrecision() {
    var rows = data.precision_sample || [];
    var body = document.getElementById("precision-rows");
    body.textContent = "";
    function counted() {
      var marked = rows.filter(function (r) { return r.right === "yes" || r.right === "no"; }).length;
      document.getElementById("precision-count").textContent = marked + " of " + plural(rows.length, "string", "strings") + " marked";
    }
    rows.forEach(function (r) {
      var rule = r.standard_id.replace(/^glossary:/, "").replace(/^pattern:/, "Pattern: ");
      var note = el("input", { type: "text", "aria-label": "Note on " + rule, maxlength: "400" });
      note.value = r.note || "";
      var status = el("span", { className: "status", "aria-live": "polite" });
      // Yes and No are buttons, so a mark is one click. Clicking the chosen one again clears it.
      var yes = el("button", { type: "button", className: "mark-button", text: "Yes", "aria-label": "Real problem: " + rule });
      var no = el("button", { type: "button", className: "mark-button", text: "No", "aria-label": "Not a problem: " + rule });
      function showMark() {
        yes.setAttribute("aria-pressed", r.right === "yes" ? "true" : "false");
        no.setAttribute("aria-pressed", r.right === "no" ? "true" : "false");
      }
      function store(right) {
        status.className = "status";
        status.textContent = "Saving…";
        save("/api/precision", { standard_id: r.standard_id, string_id: r.string_id, right: right, note: note.value })
          .then(function (saved) { r.right = saved.right; r.note = saved.note; status.textContent = "Saved"; showMark(); counted(); })
          .catch(function (e) { status.className = "status error"; status.textContent = e.message; });
      }
      yes.addEventListener("click", function () { store(r.right === "yes" ? "" : "yes"); });
      no.addEventListener("click", function () { store(r.right === "no" ? "" : "no"); });
      note.addEventListener("change", function () { store(r.right || ""); });
      showMark();
      body.appendChild(el("tr", {}, [
        el("td", {}, [el("div", { className: "row-name", text: rule }), el("div", { className: "meta", text: label(CATEGORY_LABELS, r.category) })]),
        el("td", { className: "glossary-context" }, precisionContext(r)),
        el("td", {}, [
          el("div", { text: r.excerpt || "(text not in this copy)" }),
          r.flagged ? el("div", { className: "meta", text: "Flagged: " + r.flagged }) : null,
          r.source_url ? sourceLink(r.source_url) : null
        ]),
        el("td", { className: "proposal-field" }, [el("div", { className: "mark-buttons" }, [yes, no]), status]),
        el("td", { className: "proposal-field" }, [note])
      ]));
    });
    document.getElementById("precision-empty").hidden = rows.length > 0;
    counted();
  }
  if (data.editable) renderPrecision();

  // Source data shows the strings. The review page can also switch to the terms, to review them.
  var toggles = { terms: document.getElementById("show-terms"), strings: document.getElementById("show-strings") };
  function showSource(which) {
    Object.keys(toggles).forEach(function (k) {
      toggles[k].setAttribute("aria-pressed", k === which ? "true" : "false");
      document.getElementById("source-" + k).hidden = k !== which;
    });
  }
  toggles.terms.addEventListener("click", function () { showSource("terms"); });
  toggles.strings.addEventListener("click", function () { showSource("strings"); });
  if (data.editable) showSource("terms");

  // Terms
  var termSearch = document.getElementById("term-search");
  var termStatus = document.getElementById("term-status");
  var termReview = document.getElementById("term-review");

  function renderTerms() {
    var q = termSearch.value.trim().toLowerCase();
    var status = termStatus.value;
    var review = termReview.value;
    var body = document.getElementById("term-rows");
    body.textContent = "";
    var rows = data.terms.filter(function (t) {
      if (status && t.status !== status) return false;
      if (review === "none" && t.review) return false;
      if (review && review !== "none" && t.review !== review) return false;
      if (!q) return true;
      return (t.term + " " + t.variants + " " + t.question + " " + t.definition).toLowerCase().indexOf(q) !== -1;
    });
    rows.forEach(function (t) {
      var variants = el("td", {}, t.variants.split("; ").filter(Boolean).map(function (v) {
        return el("span", { className: "chip", text: v });
      }));
      var sources = el("td", { className: "sources" }, t.sources.split(" | ").filter(Boolean).map(sourceLink));
      var ids = t.example_ids.split(" ").filter(Boolean);
      var examples = el("td");
      if (ids.length) {
        var btn = el("button", { className: "linkish", type: "button", text: "Show " + ids.length });
        btn.addEventListener("click", function () { showStrings(ids, t.term); });
        examples.appendChild(btn);
      }
      var decided = { accept: "Accepted", reject: "Rejected" }[t.review];
      var termCell = el("td", {}, [
        el("div", { className: "term", text: t.term }),
        t.definition ? el("div", { className: "definition", text: t.definition }) : null,
        decided ? el("div", { className: "definition", text: decided }) : null
      ]);
      body.appendChild(el("tr", {}, [
        termCell,
        data.editable ? reviewCell(t) : null,
        el("td", {}, [el("span", { className: "badge " + t.status, text: label(TERM_STATUS_LABELS, t.status) })]),
        el("td", { className: "question-text", text: t.question }),
        variants,
        el("td", { className: "num", text: t.pages }),
        sources,
        examples
      ]));
    });
    document.getElementById("term-empty").hidden = rows.length > 0;
    document.getElementById("term-count").textContent = rows.length + " of " + plural(data.terms.length, "term", "terms");
  }
  [termSearch, termStatus, termReview].forEach(function (c) { c.addEventListener("input", renderTerms); });

  function reviewCell(t) {
    var label = "Review for " + t.term;
    var select = el("select", { "aria-label": label });
    [["", "Not reviewed"], ["accept", "Accept"], ["reject", "Reject"]].forEach(function (o) {
      var option = el("option", { value: o[0], text: o[1] });
      if (t.review === o[0]) option.selected = true;
      select.appendChild(option);
    });
    var definition = el("textarea", { "aria-label": "Definition of " + t.term, placeholder: "Definition, in your own words", maxlength: "400" });
    definition.value = t.definition || "";
    var status = el("span", { className: "status", role: "status" });
    var button = el("button", { className: "save", type: "button", text: "Save" });
    button.addEventListener("click", function () {
      status.className = "status";
      status.textContent = "Saving…";
      save("/api/term", { key: t.key, review: select.value, definition: definition.value })
        .then(function (row) {
          t.review = row.review;
          t.definition = row.definition;
          status.textContent = "Saved";
        })
        .catch(function (e) {
          status.className = "status error";
          status.textContent = e.message;
        });
    });
    return el("td", { className: "review" }, [
      select, definition, el("div", { className: "row-actions" }, [button, status])
    ]);
  }

  // Glossary (read-only: a person edits glossary.csv by hand, or applies accepted proposals)
  var glossarySearch = document.getElementById("glossary-search");
  var glossaryStatus = document.getElementById("glossary-status");
  var glossaryBasis = document.getElementById("glossary-basis");
  data.allowed.glossary_basis.forEach(function (b) {
    glossaryBasis.appendChild(el("option", { value: b, text: label(BASIS_LABELS, b) }));
  });

  function renderGlossary() {
    var q = glossarySearch.value.trim().toLowerCase();
    var status = glossaryStatus.value;
    var basis = glossaryBasis.value;
    var body = document.getElementById("glossary-rows");
    body.textContent = "";
    var rows = data.glossary.filter(function (g) {
      if (status && g.status !== status) return false;
      if (basis && g.basis !== basis) return false;
      if (!q) return true;
      return (g.term + " " + g.use_instead + " " + (g.reason || "") + " " + g.definition).toLowerCase().indexOf(q) !== -1;
    });
    // Words to avoid first, then retired names, then the terms to use. The sort is stable,
    // so each group keeps the glossary's own order.
    var STATUS_ORDER = { avoid: 0, deprecated: 1, use: 2 };
    rows = rows.slice().sort(function (a, b) { return (STATUS_ORDER[a.status] ?? 3) - (STATUS_ORDER[b.status] ?? 3); });
    rows.forEach(function (g) {
      body.appendChild(el("tr", {}, [
        el("td", { className: "term", text: g.term }),
        el("td", {}, [el("span", { className: "chip", text: label(STATUS_LABELS, g.status) })]),
        el("td", { text: g.use_instead }),
        el("td", { text: g.reason || "" }),
        el("td", { className: "definition prose-cell", text: g.definition }),
        el("td", { className: "sources" }, [
          el("div", { text: label(BASIS_LABELS, g.basis) }),
          g.source_url ? sourceLink(g.source_url) : null
        ])
      ]));
    });
    document.getElementById("glossary-empty").hidden = rows.length > 0;
    document.getElementById("glossary-count").textContent = rows.length + " of " + plural(data.glossary.length, "term", "terms");
  }
  [glossarySearch, glossaryStatus, glossaryBasis].forEach(function (c) { c.addEventListener("input", renderGlossary); });

  // Glossary proposals (review mode only). Each change saves straight away; only the
  // Apply accepted button writes to glossary.csv.
  var proposalSection = document.getElementById("proposal-section");
  var proposalChange = document.getElementById("proposal-change");
  var proposalDecision = document.getElementById("proposal-decision");
  var applyButton = document.getElementById("proposal-apply");
  var applyStatus = document.getElementById("proposal-apply-status");
  // Sections keep the draft's order, not alphabetical order.
  var sectionNames = [];
  data.glossary_proposals.forEach(function (p) {
    if (sectionNames.indexOf(p.section) === -1) sectionNames.push(p.section);
  });
  sectionNames.forEach(function (s) { proposalSection.appendChild(el("option", { value: s, text: s })); });

  function acceptedCount() {
    return data.glossary_proposals.filter(function (p) { return p.decision === "accept"; }).length;
  }
  function updateApplyButton() {
    var n = acceptedCount();
    applyButton.textContent = "Apply accepted (" + n + ")";
    applyButton.disabled = n === 0;
  }

  // A value the file has but the list doesn't is still shown, so nothing is hidden.
  function choiceSelect(label, values, chosen) {
    var select = el("select", { "aria-label": label });
    var list = values.indexOf(chosen) === -1 ? [chosen].concat(values) : values;
    list.forEach(function (v) {
      var option = el("option", { value: v, text: v || "(blank)" });
      if (v === chosen) option.selected = true;
      select.appendChild(option);
    });
    return select;
  }

  function proposalRow(p) {
    var applied = p.decision === "applied";
    var choices = applied ? [["applied", "Applied"]] : [["", "Not reviewed"], ["accept", "Accept"], ["reject", "Reject"]];
    var decision = el("select", { "aria-label": "Review for " + p.term });
    choices.forEach(function (o) {
      var option = el("option", { value: o[0], text: o[1] });
      if (p.decision === o[0]) option.selected = true;
      decision.appendChild(option);
    });
    var status = choiceSelect("Status for " + p.term, data.allowed.glossary_status, p.status);
    var useInstead = el("input", { type: "text", "aria-label": "Use instead of " + p.term, maxlength: "400" });
    useInstead.value = p.use_instead;
    var definition = el("textarea", { "aria-label": "Definition of " + p.term, maxlength: "400" });
    definition.value = p.definition;
    var basis = choiceSelect("Based on, for " + p.term, data.allowed.glossary_basis, p.basis);
    var saved = el("span", { className: "status", role: "status" });
    var fields = [decision, status, useInstead, definition, basis];

    function saveRow() {
      saved.className = "status";
      saved.textContent = "Saving…";
      save("/api/proposal", {
        term: p.term, decision: decision.value, status: status.value,
        use_instead: useInstead.value, definition: definition.value, basis: basis.value
      }).then(function (result) {
        Object.keys(result.row).forEach(function (k) { p[k] = result.row[k]; });
        if (result.problems.length) {
          saved.className = "status error";
          saved.textContent = "Saved, but it won't pass the glossary check: " + result.problems.join("; ");
        } else {
          saved.textContent = "Saved";
        }
        updateApplyButton();
      }).catch(function (e) {
        saved.className = "status error";
        saved.textContent = e.message;
      });
    }
    fields.forEach(function (f) {
      f.disabled = applied;
      f.addEventListener("change", saveRow);
    });

    var evidence = el("td");
    if (p.evidence_id) {
      var show = el("button", { className: "linkish", type: "button", text: p.evidence_id });
      show.addEventListener("click", function () { showStrings([p.evidence_id], p.term); });
      evidence.appendChild(show);
    }
    return el("tr", {}, [
      el("td", {}, [
        el("div", { className: "term", text: p.term }),
        el("span", { className: "chip", text: p.change === "add" ? "new term" : "update" }),
        p.source_url ? el("div", { className: "sources" }, [sourceLink(p.source_url)]) : null
      ]),
      el("td", { className: "proposal-field" }, [decision, saved]),
      el("td", { className: "proposal-field" }, [status]),
      el("td", { className: "proposal-field proposal-text" }, [useInstead]),
      el("td", { className: "proposal-field proposal-text" }, [definition]),
      el("td", { className: "proposal-field" }, [basis]),
      el("td", { className: "definition question-text", text: p.note }),
      evidence
    ]);
  }

  function renderProposals() {
    var section = proposalSection.value;
    var change = proposalChange.value;
    var decision = proposalDecision.value;
    var body = document.getElementById("proposal-rows");
    body.textContent = "";
    var rows = data.glossary_proposals.filter(function (p) {
      if (section && p.section !== section) return false;
      if (change && p.change !== change) return false;
      if (decision === "none") return !p.decision;
      return !decision || p.decision === decision;
    });
    rows.forEach(function (p) { body.appendChild(proposalRow(p)); });
    document.getElementById("proposal-empty").hidden = rows.length > 0;
    document.getElementById("proposal-count").textContent =
      rows.length + " of " + data.glossary_proposals.length + " proposals";
    updateApplyButton();
  }
  [proposalSection, proposalChange, proposalDecision].forEach(function (c) { c.addEventListener("input", renderProposals); });

  applyButton.addEventListener("click", function () {
    var n = acceptedCount();
    if (!window.confirm("Write " + n + " accepted " + (n === 1 ? "row" : "rows") + " into glossary.csv?")) return;
    applyStatus.className = "status";
    applyStatus.textContent = "Applying…";
    save("/api/proposals/apply", {}).then(function (result) {
      data.glossary_proposals.forEach(function (p) { if (p.decision === "accept") p.decision = "applied"; });
      data.glossary = result.glossary;
      renderGlossary();
      renderProposals();
      applyStatus.textContent = result.applied + (result.applied === 1 ? " row" : " rows") +
        " applied to glossary.csv. Run `content check` to update the Words to fix tab.";
    }).catch(function (e) {
      applyStatus.className = "status error";
      applyStatus.textContent = e.message;
    });
  });

  // Test a line of copy: the same matching as the pplx-content skill's check_text.py, run on pasted text.
  var tryText = document.getElementById("try-text");
  var tryStatus = document.getElementById("try-status");
  var tryResult = document.getElementById("try-result");
  var tryProblems = document.getElementById("try-problems");
  function renderTry() {
    tryResult.textContent = "";
    tryProblems.textContent = "";
    tryResult.hidden = true;
    if (!tryText.value.trim()) { tryStatus.textContent = ""; return; }
    var out = checkText(tryText.value, data.glossary, company, data.check_exceptions);
    tryStatus.textContent = out.problems.length
      ? plural(out.problems.length, "problem", "problems") + " found."
      : "No problems found.";
    if (!out.problems.length) return;
    tryResult.hidden = false;
    out.lines.forEach(function (line, i) {
      var marks = out.problems.filter(function (p) { return p.line === i + 1; });
      var at = 0;
      marks.forEach(function (p) {
        var start = p.column - 1;
        if (start < at) return;
        tryResult.appendChild(document.createTextNode(line.slice(at, start)));
        tryResult.appendChild(el("mark", { text: line.substr(start, p.length) }));
        at = start + p.length;
      });
      tryResult.appendChild(document.createTextNode(line.slice(at) + "\n"));
    });
    out.problems.forEach(function (p) {
      tryProblems.appendChild(el("li", { text: p.rule }));
    });
  }
  document.getElementById("try-run").addEventListener("click", renderTry);
  // Results for the old text would be wrong for the new text, so they go until it's checked.
  tryText.addEventListener("input", function () {
    tryStatus.textContent = "";
    tryResult.hidden = true;
    tryProblems.textContent = "";
  });
  // The config can name the samples. Without that, the page picks its own.
  var samples = (data.try_samples || []).length
    ? data.try_samples
    : sampleLines(data.rules || [], data.glossary, company);
  var samplesBox = document.getElementById("try-samples");
  if (samples.length) {
    document.getElementById("try-samples-label").textContent =
      "Or try a string from " + company + "'s public pages:";
    samples.forEach(function (text) {
      var chip = el("button", { className: "chip", type: "button", text: text });
      chip.addEventListener("click", function () {
        tryText.value = text;
        renderTry();
      });
      samplesBox.appendChild(chip);
    });
    samplesBox.hidden = false;
  }

  // Check: one row per term, in the order `content view` sorts them. Patterns have their own tab.
  var rules = (data.rules || []).filter(function (r) { return r.kind !== "pattern"; });
  var ruleSearch = document.getElementById("rule-search");
  var ruleCategory = document.getElementById("rule-category");
  var ruleSurface = document.getElementById("rule-surface");
  var ruleSurfaces = {};
  rules.forEach(function (r) { r.surfaces.forEach(function (s) { ruleSurfaces[s] = true; }); });
  // The surfaces a person reads inside the product, as in view.py's PRODUCT_SURFACES.
  var PRODUCT_SURFACES = ["web-app", "ios-app", "comet"];
  var PRODUCT = "product";
  ruleSurface.appendChild(el("option", { value: PRODUCT, text: "In the product only" }));
  // A row cut down to its in-product strings, or null if it has none.
  function inProduct(r) {
    var shown = r.strings.filter(function (s) { return PRODUCT_SURFACES.indexOf(s.surface) !== -1; });
    if (!shown.length) return null;
    var cut = {};
    Object.keys(r).forEach(function (k) { cut[k] = r[k]; });
    cut.strings = shown;
    cut.count = shown.length;
    cut.more = { strings: 0, pages: [] };
    cut.surfaces = r.surfaces.filter(function (s) { return PRODUCT_SURFACES.indexOf(s) !== -1; });
    return cut;
  }
  Object.keys(ruleSurfaces).sort().forEach(function (s) {
    ruleSurface.appendChild(el("option", { value: s, text: label(SURFACE_LABELS, s) }));
  });
  // Only the kinds of problem that something has are offered, in reading order.
  data.allowed.finding_category.filter(function (c) {
    return rules.some(function (r) { return r.categories.indexOf(c) !== -1; });
  }).forEach(function (c) { ruleCategory.appendChild(el("option", { value: c, text: label(CATEGORY_LABELS, c) })); });

  function quoted(word) { return "'" + word + "'"; }
  function listOf(words) {
    if (words.length < 3) return words.join(" or ");
    return words.slice(0, -1).join(", ") + ", or " + words[words.length - 1];
  }
  // True where the word before a flagged word is the first word of a two-word option, as in
  // "effort presets" with "effort level" to use. Only the second word is swapped in.
  function wordBefore(parts, i) {
    var left = /(\S+)\s+$/.exec(parts.slice(0, i).map(function (p) { return p[0]; }).join(""));
    return left ? left[1].toLowerCase().replace(/^[^a-z0-9]+|[^a-z0-9]+$/g, "") : "";
  }

  // The options for one flagged word, in its form: plural, "-s" verb, or a capital where it
  // starts the string or a sentence.
  function fitted(parts, i, member) {
    var form = parts[i][0];
    var before = parts.slice(0, i).map(function (p) { return p[0]; }).join("");
    var starts = !before.trim() || /[.!?]\s+$/.test(before);
    return optionsOf(member).map(function (option) {
      var out = agree(form, member.term, option, company);
      return starts && /^[A-Z]/.test(form) ? out.charAt(0).toUpperCase() + out.slice(1) : out;
    });
  }

  function optionsOf(r) {
    return (r.use_instead || "").split(",").map(function (o) { return o.trim(); }).filter(Boolean);
  }

  // What to do about a term or pattern, in a few words.
  function ruleAction(r) {
    if (r.kind === "pattern") return "Use the suggested string (see Patterns)";
    if (r.kind === "write") return "Change to " + quoted(r.term);
    var options = [];
    (r.members && r.members.length ? r.members : [r]).forEach(function (m) {
      optionsOf(m).forEach(function (o) { if (options.indexOf(o) === -1) options.push(o); });
    });
    if (options.length) return "Replace with " + listOf(options.map(quoted));
    return "Reword without " + quoted(r.term);
  }

  // What the row is called: the words that were flagged. A term to use is flagged for the
  // other ways it's written, so those are the name.
  function ruleName(r) {
    if (r.kind === "pattern") return r.message || r.term;
    if (r.kind === "write" && r.forms.length) return r.forms.join(", ");
    return r.term;
  }

  // True where the word before or after a flagged word is already the replacement, as in
  // "effort preset" with "effort" to use: swapping would give "effort effort".
  function repeatsNeighbor(parts, i, r) {
    if (r.kind === "write" || r.kind === "pattern") return false;
    var options = optionsOf(r);
    if (!options.length) return false;
    var before = parts.slice(0, i).map(function (p) { return p[0]; }).join("");
    var after = parts.slice(i + 1).map(function (p) { return p[0]; }).join("");
    var left = /(\S+)\s+$/.exec(before);
    var right = /^\s+(\S+)/.exec(after);
    function bare(w) { return w.toLowerCase().replace(/^[^a-z0-9]+|[^a-z0-9]+$/g, ""); }
    return options.some(function (o) {
      var words = o.toLowerCase().split(/\s+/);
      return (left && bare(left[1]) === words[words.length - 1]) || (right && bare(right[1]) === words[0]);
    });
  }

  // The tooltip on a flagged word says why, then what to write.
  function flagTip(r, parts, i) {
    var form = parts[i][0];
    if (r.kind === "write") return "Write " + quoted(agree(form, r.term, r.term, company)) + ".";
    var member = memberFor(r, form, company);
    var why = (member.reason || "").trim().replace(/\.+$/, "");
    return "Don't use " + quoted(form) + (why ? ", because " + why : "") + ". " + fixFor(r, parts, i) + ".";
  }

  // Text in parts, as the build cut it, with the marked parts in <mark>.
  function markedParts(parts) {
    return parts.map(function (part) {
      return part[1] ? el("mark", { text: part[0] }) : document.createTextNode(part[0]);
    });
  }

  // The words with a problem are underlined, and say why on hover or focus.
  function flaggedParts(parts, r) {
    return parts.map(function (part, i) {
      if (!part[1]) return document.createTextNode(part[0]);
      return el("mark", { className: "flag", tabindex: "0" }, [
        document.createTextNode(part[0]),
        el("span", { className: "tip", text: flagTip(r, parts, i) })
      ]);
    });
  }

  var STRINGS_SHOWN = 5;

  // The change for one flagged word, said in words: what is written now, and what to write.
  function fixFor(r, parts, i) {
    var form = parts[i][0];
    if (r.kind === "write") {
      return "Change " + quoted(form) + " to " + quoted(agree(form, r.term, r.term, company));
    }
    var member = memberFor(r, form, company);
    var options = fitted(parts, i, member);
    if (options.length && repeatsNeighbor(parts, i, member)) {
      var split = options[0].split(" ");
      if (split.length > 1 && wordBefore(parts, i) === split[0].toLowerCase()) {
        return "Change " + quoted(form) + " to " + quoted(split.slice(1).join(" "));
      }
      options = [];
    }
    if (options.length) return "Change " + quoted(form) + " to " + listOf(options.map(quoted));
    return "Reword without " + quoted(form);
  }

  // One string: as written with the problem underlined, then the change, then its page.
  function stringRow(s, r) {
    var fixes = [];
    s.parts.forEach(function (part, i) {
      if (!part[1]) return;
      var fix = fixFor(r, s.parts, i);
      if (fixes.indexOf(fix) === -1) fixes.push(fix);
    });
    // An excerpt stops at 20 words, so the flagged words can fall past its end.
    if (!fixes.length) fixes = [ruleAction(r)];
    return el("tr", {}, [
      el("td", {}, flaggedParts(s.parts, r)),
      el("td", {}, fixes.map(function (text) { return el("div", { text: text }); })),
      el("td", { className: "string-page" }, [s.source_url ? sourceLink(s.source_url) : null])
    ]);
  }

  // A string whose text isn't in this copy: its page is the only thing to show.
  function pageRow(url, r) {
    return el("tr", {}, [
      el("td", { className: "meta", text: "The text isn't in this copy." }),
      el("td", { text: ruleAction(r) }),
      el("td", { className: "string-page" }, [sourceLink(url)])
    ]);
  }

  // The section for the rest repeats the columns, so it has no header of its own.
  function stringsTable(rows, headed) {
    var head = headed ? [el("thead", {}, [el("tr", {}, [
      el("th", { scope: "col", text: "String as written, problem underlined" }),
      el("th", { scope: "col", text: "Suggested fix" }),
      el("th", { scope: "col", text: "Page" })
    ])])] : [];
    return el("table", { className: "strings-table" }, head.concat([el("tbody", {}, rows)]));
  }

  // What opens under a row: five strings, then one section for all the rest.
  function ruleBody(r) {
    var body = [];
    if (r.strings.length) body.push(stringsTable(r.strings.slice(0, STRINGS_SHOWN).map(function (s) { return stringRow(s, r); }), true));
    var rest = r.strings.slice(STRINGS_SHOWN).map(function (s) { return stringRow(s, r); });
    var pages = r.more.pages.map(function (url) { return pageRow(url, r); });
    var left = Math.max(r.strings.length - STRINGS_SHOWN, 0) + r.more.strings;
    if (left) {
      var inside = [stringsTable(rest.concat(pages), false)];
      body.push(el("details", { className: "more-strings" }, [
        el("summary", { text: "Show " + plural(left, "more string", "more strings") })
      ].concat(inside)));
    }
    return el("div", { className: "rule-body" }, body);
  }

  // One term or pattern: a row, and a hidden row under it that opens to show its strings.
  function ruleRows(r, index) {
    var id = "rule-body-" + index;
    var detail = el("tr", { className: "rule-detail", id: id, hidden: "" }, [
      el("td", { colspan: "5" }, [ruleBody(r)])
    ]);
    var caret = el("span", { className: "row-caret", "aria-hidden": "true", text: "▸" });
    var toggle = el("button", { className: "row-toggle", type: "button", "aria-expanded": "false", "aria-controls": id }, [
      caret,
      el("span", { className: "row-name", text: ruleName(r) })
    ]);
    toggle.addEventListener("click", function () {
      var open = toggle.getAttribute("aria-expanded") !== "true";
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      caret.textContent = open ? "▾" : "▸";
      detail.hidden = !open;
    });
    var action = [el("div", { className: "action-text", text: ruleAction(r) })];
    if (r.reason) action.push(el("div", { className: "reason", text: "Because " + r.reason.replace(/\.+$/, "") + "." }));
    var row = el("tr", { className: "rule-row" }, [
      el("td", { className: "rule-name" }, [toggle]),
      el("td", {}, r.categories.map(function (c) { return el("span", { className: "chip", text: label(CATEGORY_LABELS, c) }); })),
      el("td", { className: "rule-action" }, action),
      el("td", {}, r.surfaces.map(function (surface) { return el("span", { className: "chip", text: label(SURFACE_LABELS, surface) }); })),
      el("td", { className: "num", text: formatNumber(r.count) })
    ]);
    return [row, detail];
  }

  // The summary tiles: how many terms or patterns have each kind of problem. A tile filters the table.
  var CATEGORY_HELP = {
    "avoided term": "Words the glossary says not to use",
    "retired name": "Old names that were replaced",
    "capitalization": "Terms written with other capital letters",
    "spelling or spacing": "Terms spelled or spaced another way",
    "other variant": "Other ways of writing a term",
    "same message, different words": "Messages said in different words"
  };
  var tileBox = document.getElementById("rule-tiles");
  var tileButtons = {};
  data.allowed.finding_category.forEach(function (c) {
    var n = rules.filter(function (r) { return r.categories.indexOf(c) !== -1; }).length;
    if (!n) return;
    var tile = el("button", { className: "tile", type: "button", "aria-pressed": "false" }, [
      el("span", { className: "tile-number", text: formatNumber(n) }),
      el("span", { className: "tile-title", text: label(CATEGORY_LABELS, c) }),
      el("span", { className: "tile-help", text: CATEGORY_HELP[c] || "" })
    ]);
    tile.addEventListener("click", function () {
      ruleCategory.value = ruleCategory.value === c ? "" : c;
      renderRules();
    });
    tileButtons[c] = tile;
    tileBox.appendChild(tile);
  });
  if (data.overview) {
    document.getElementById("found-line").textContent = plural(data.overview.term_strings, "string has", "strings have") +
      " a problem";
  }

  function renderRules() {
    var q = ruleSearch.value.trim().toLowerCase();
    var category = ruleCategory.value;
    var surface = ruleSurface.value;
    var list = document.getElementById("rule-list");
    list.textContent = "";
    var pool = surface === PRODUCT ? rules.map(inProduct).filter(Boolean) : rules;
    var rows = pool.filter(function (r) {
      if (category && r.categories.indexOf(category) === -1) return false;
      if (surface && surface !== PRODUCT && r.surfaces.indexOf(surface) === -1) return false;
      var haystack = [r.standard_id, r.term, r.use_instead, r.reason, r.message, r.wording].concat(r.forms).join(" ").toLowerCase();
      return !q || haystack.indexOf(q) !== -1;
    });
    rows.forEach(function (r, i) { ruleRows(r, i).forEach(function (tr) { list.appendChild(tr); }); });
    Object.keys(tileButtons).forEach(function (c) { tileButtons[c].setAttribute("aria-pressed", c === category ? "true" : "false"); });
    document.getElementById("rule-empty").hidden = rows.length > 0;
    document.getElementById("rule-count").textContent = rows.length + " of " + plural(rules.length, "term", "terms");
  }
  [ruleSearch, ruleCategory, ruleSurface].forEach(function (c) { c.addEventListener("input", renderRules); });

  // Patterns
  // One version of the message as it's written today, with the pages that use it.
  function versionItem(v) {
    var text = v.parts.length
      ? el("div", { className: "version-text" }, markedParts(v.parts))
      : el("div", { className: "meta", text: "This version's text isn't in this copy." });
    return el("li", {}, [text, el("details", {}, [
      el("summary", { text: plural(v.pages.length, "page", "pages") }),
      el("ul", {}, v.pages.map(function (url) { return el("li", {}, [sourceLink(url)]); }))
    ])]);
  }

  // The most common versions of the message, from the one on the most pages down.
  var VERSIONS_SHOWN = 3;

  // Today's versions beside the one string to reuse, then the question for the team. One
  // button shows the rest of the versions in the same list, so the question stays below
  // them. A pattern has no visible headline: the versions say what the message is.
  function patternBlock(p, productOnly) {
    var versions = productOnly ? p.versions.filter(function (v) { return v.product; }) : p.versions;
    var count = plural(versions.length, "version", "versions");
    var pages = {};
    versions.forEach(function (v) { v.pages.forEach(function (url) { pages[url] = true; }); });
    var label = productOnly
      ? "In the product: " + count
      : "Today: " + count + " on " + plural(Object.keys(pages).length, "page", "pages");
    var items = versions.map(versionItem);
    var rest = items.slice(VERSIONS_SHOWN);
    var listId = "versions-" + p.pattern_id;
    var today = [
      el("div", { className: "ba-label", text: label }),
      el("ul", { className: "versions", id: listId }, items)
    ];
    if (rest.length) {
      rest.forEach(function (item) { item.hidden = true; });
      var all = "Show all " + count;
      var toggle = el("button", { className: "linkish", type: "button", "aria-expanded": "false",
        "aria-controls": listId, text: all });
      toggle.addEventListener("click", function () {
        var open = toggle.getAttribute("aria-expanded") !== "true";
        toggle.setAttribute("aria-expanded", open ? "true" : "false");
        toggle.textContent = open ? "Show fewer" : all;
        rest.forEach(function (item) { item.hidden = !open; });
      });
      today.push(toggle);
    }
    var suggested = [
      el("div", { className: "ba-label", text: "Suggested string" }),
      el("div", { className: "version-text", text: p.shared_wording })
    ];
    (p.reasons || []).forEach(function (r) {
      suggested.push(el("p", { className: "why", text:
        "Don't use " + quoted(r.term) + ", because " + r.reason.replace(/\.+$/, "") + "." }));
    });
    if (p.how_to_use) suggested.push(el("p", { className: "why", text: "How to use it: " + p.how_to_use }));
    // The same idea worded for other places, where one string for everywhere would read wrong.
    if ((p.places || []).length) {
      suggested.push(el("div", { className: "ba-label places-label", text: "In other places (drafts)" }));
      suggested.push(el("dl", { className: "places" }, [].concat.apply([], p.places.map(function (x) {
        return [el("dt", { text: x.place }), el("dd", { className: "version-text", text: x.wording })];
      }))));
    }

    return el("article", { className: "pattern", id: "pattern-" + p.pattern_id }, [
      el("h3", { className: "sr-only", text: p.message }),
      el("div", { className: "before-after" }, [
        el("div", { className: "ba-side today" }, today),
        el("div", { className: "ba-side suggested" }, suggested)
      ]),
      el("p", { className: "ask" }, [el("strong", { text: "Question: " }), document.createTextNode(p.question)])
    ]);
  }

  var patternsAll = document.getElementById("patterns-all");
  var patternsProduct = document.getElementById("patterns-product");
  function inProduct(p) { return p.versions.some(function (v) { return v.product; }); }
  [patternsAll, patternsProduct].forEach(function (button) {
    button.addEventListener("click", function () {
      patternsAll.setAttribute("aria-pressed", String(button === patternsAll));
      patternsProduct.setAttribute("aria-pressed", String(button === patternsProduct));
      renderPatterns();
    });
  });

  function renderPatterns() {
    var list = document.getElementById("pattern-list");
    list.textContent = "";
    var productOnly = patternsProduct.getAttribute("aria-pressed") === "true";
    patternsAll.querySelector(".count").textContent = formatNumber(patterns.length);
    patternsProduct.querySelector(".count").textContent = formatNumber(patterns.filter(inProduct).length);
    var rows = patterns.filter(function (p) {
      return !productOnly || inProduct(p);
    }).sort(function (a, b) { return b.first - a.first || b.pages - a.pages || b.variants - a.variants; });
    rows.forEach(function (p) { list.appendChild(patternBlock(p, productOnly)); });
    document.getElementById("pattern-count").textContent = rows.length + " of " + plural(patterns.length, "pattern", "patterns");
    document.getElementById("pattern-empty").hidden = rows.length > 0;
  }

  // App strings (review mode only)
  function fillSelect(id, values, chosen) {
    var select = document.getElementById(id);
    values.forEach(function (v) {
      var option = el("option", { value: v, text: v });
      if (v === chosen) option.selected = true;
      select.appendChild(option);
    });
  }
  function wordCount(text) { return text.trim() ? text.trim().split(/\s+/).length : 0; }

  function renderAppStrings() {
    var body = document.getElementById("string-rows");
    body.textContent = "";
    data.typed_strings.forEach(function (s) {
      var remove = el("button", { className: "linkish", type: "button", text: "Remove", "aria-label": "Remove " + s.text });
      remove.addEventListener("click", function () {
        save("/api/strings/remove", s).then(function () {
          data.typed_strings = data.typed_strings.filter(function (x) { return x !== s; });
          renderAppStrings();
        }).catch(function (e) { alert(e.message); });
      });
      body.appendChild(el("tr", {}, [
        el("td", { text: s.text }),
        el("td", { text: s.kind }),
        el("td", { text: s.surface }),
        el("td", { text: s.stage }),
        el("td", { className: "sources" }, [sourceLink(s.source_url)]),
        el("td", { className: "nowrap date", text: s.captured_on }),
        el("td", {}, [remove])
      ]));
    });
    document.getElementById("string-empty").hidden = data.typed_strings.length > 0;
  }

  if (data.editable) {
    var appSurfaces = data.allowed.surface.filter(function (v) { return ["web-app", "ios-app", "comet", "email"].indexOf(v) !== -1; });
    fillSelect("s-kind", data.allowed.kind.filter(function (v) { return v !== "parameter"; }), "button");
    fillSelect("s-surface", appSurfaces, "web-app");
    fillSelect("s-stage", data.allowed.stage, "other");
    document.getElementById("s-date").value = data.today;
    var text = document.getElementById("s-text");
    var words = document.getElementById("s-words");
    text.addEventListener("input", function () {
      var n = wordCount(text.value);
      words.textContent = n + " of 20 words";
      words.className = n > 20 ? "status error" : "status";
    });
    document.getElementById("string-form").addEventListener("submit", function (e) {
      e.preventDefault();
      var status = document.getElementById("s-status");
      var entry = {
        text: text.value,
        kind: document.getElementById("s-kind").value,
        surface: document.getElementById("s-surface").value,
        stage: document.getElementById("s-stage").value,
        captured_on: document.getElementById("s-date").value,
        source_url: document.getElementById("s-url").value
      };
      status.className = "status";
      status.textContent = "Adding…";
      save("/api/strings/add", entry).then(function (row) {
        data.typed_strings.push(row);
        renderAppStrings();
        text.value = "";
        words.textContent = "0 of 20 words";
        status.textContent = "Added. The rest of the form is kept for the next string.";
        text.focus();
      }).catch(function (err) {
        status.className = "status error";
        status.textContent = err.message;
      });
    });
    renderAppStrings();
    renderProposals();
  }

  // Strings: every collected string. The code calls them strings, after strings.csv.
  var stringSearch = document.getElementById("strings-search");
  var stringSurface = document.getElementById("strings-surface");
  data.values.surface.forEach(function (v) {
    stringSurface.appendChild(el("option", { value: v, text: label(SURFACE_LABELS, v) }));
  });
  stringSurface.addEventListener("input", function () { shown = PAGE; renderStrings(); });
  stringSearch.addEventListener("input", function () { shown = PAGE; renderStrings(); });
  document.getElementById("strings-more").addEventListener("click", function () { shown += PAGE; renderStrings(); });
  document.getElementById("strings-clear").addEventListener("click", function () { idFilter = null; shown = PAGE; renderStrings(); });

  function showStrings(ids, term) {
    idFilter = { ids: ids, term: term };
    shown = PAGE;
    renderStrings();
    showSource("strings");
    openView("source");
    window.scrollTo(0, 0);
  }

  function renderStrings() {
    var q = stringSearch.value.trim().toLowerCase();
    var surface = stringSurface.value;
    var rows = data.strings.filter(function (s) {
      if (idFilter && idFilter.ids.indexOf(s.id) === -1) return false;
      if (surface && s.surface !== surface) return false;
      if (!q) return true;
      return (s.excerpt + " " + s.source_url).toLowerCase().indexOf(q) !== -1;
    });
    var body = document.getElementById("strings-rows");
    body.textContent = "";
    rows.slice(0, shown).forEach(function (s) {
      // Without the local cache, most strings have no text. The row still shows where it is.
      var text = s.excerpt
        ? el("td", { className: "prose-cell", text: s.excerpt })
        : el("td", { className: "definition prose-cell", text: "Not on this computer. Open the source to read it." });
      body.appendChild(el("tr", {}, [
        text,
        el("td", { className: "nowrap", text: label(SURFACE_LABELS, s.surface) }),
        el("td", { className: "sources" }, [sourceLink(s.source_url)]),
        el("td", { className: "nowrap date", text: s.captured_on })
      ]));
    });
    var clear = document.getElementById("strings-clear");
    clear.hidden = !idFilter;
    if (idFilter) clear.textContent = "Showing examples for " + idFilter.term + ". Show all";
    document.getElementById("strings-empty").hidden = rows.length > 0;
    document.getElementById("strings-more").hidden = rows.length <= shown;
    var count = "Showing " + formatNumber(Math.min(shown, rows.length)) + " of " + plural(rows.length, "string", "strings");
    if (rows.length !== data.strings.length) count += " (" + formatNumber(data.strings.length) + " in all)";
    document.getElementById("strings-count").textContent = count;
  }

  // Overview
  function step(lead, rest) {
    var parts = typeof rest === "string" ? [document.createTextNode(" " + rest)] : rest;
    return el("li", {}, [el("strong", { text: lead })].concat(parts));
  }

  function renderOverview() {
    var o = data.overview;
    // `content review` keeps the code it started with, so an older server sends no overview.
    if (!o) {
      document.getElementById("panel-overview").textContent = "Restart `content review` to see the overview.";
      return;
    }
    var steps = document.getElementById("steps");
    [
      step("Collect.", "I crawled " + plural(o.pages, "public Perplexity page", "public Perplexity pages") +
        " and took text from my screenshots of the product. Then I split it all into strings: " +
        "sentences, headings, API parameters, buttons, and so on."),
      step("Define.", "I built a glossary of the major terms used across Perplexity content, and took some " +
        "informed guesses at their definitions, retired names, and a list of words to avoid."),
      step("Check.", "I built checks that compare strings with the glossary and the patterns. " +
        plural(o.breaking_strings, "string has", "strings have") + " at least one problem, like using a word to avoid, " +
        "using a retired name, or using inconsistent capital letters and spelling."),
      step("Patterns.", "A script listed sentences that look alike. I used an LLM to help compare them and draft " +
        "shared strings, then picked the real ones as prototype patterns."),
      step("Skills.", [
        document.createTextNode(" I also packaged the glossary and patterns as the "),
        el("a", { href: "https://github.com/kieranforde1/perplexity-content-design-tools/tree/main/pplx-content",
          target: "_blank", rel: "noopener noreferrer", text: "pplx-content skill" }),
        document.createTextNode(", which helps a writer or an AI tool use the right words and shared strings. " +
          "Its script catches term problems in a draft, in code or in a code review, before they ship.")
      ])
    ].forEach(function (li) { steps.appendChild(li); });
  }

  // About: its counts come from the data, so they stay right after a re-run.
  function renderAbout() {
    var about = data.about || {};
    var counts = { candidates: about.candidates, terms: data.terms.length, sample: about.sample };
    Array.prototype.forEach.call(document.querySelectorAll("[data-about]"), function (span) {
      var n = counts[span.getAttribute("data-about")];
      span.textContent = n === undefined ? "" : formatNumber(n);
    });
  }

  renderOverview();
  renderAbout();
  renderTerms();
  renderGlossary();
  renderRules();
  renderPatterns();
  renderStrings();
})();
