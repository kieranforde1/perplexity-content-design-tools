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
  }

  // Tabs
  var tabs = Array.prototype.slice.call(document.querySelectorAll('[role="tab"]:not([hidden])'));
  function selectTab(tab) {
    tabs.forEach(function (t) {
      var on = t === tab;
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute("aria-controls")).hidden = !on;
    });
    tab.focus();
  }
  tabs.forEach(function (tab, i) {
    tab.addEventListener("click", function () { selectTab(tab); });
    tab.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") selectTab(tabs[(i + 1) % tabs.length]);
      if (e.key === "ArrowLeft") selectTab(tabs[(i - 1 + tabs.length) % tabs.length]);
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

  // Source data: Terms or Strings, one at a time.
  var toggles = { terms: document.getElementById("show-terms"), strings: document.getElementById("show-strings") };
  function showSource(which) {
    Object.keys(toggles).forEach(function (k) {
      toggles[k].setAttribute("aria-pressed", k === which ? "true" : "false");
      document.getElementById("source-" + k).hidden = k !== which;
    });
  }
  toggles.terms.addEventListener("click", function () { showSource("terms"); });
  toggles.strings.addEventListener("click", function () { showSource("strings"); });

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
        " applied to glossary.csv. Run `content check` to update the Check tab.";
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
  var samples = sampleLines(data.rules || [], data.glossary, company);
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
  function optionsOf(r) {
    return (r.use_instead || "").split(",").map(function (o) { return o.trim(); }).filter(Boolean);
  }

  // What to do about a term or pattern, in a few words.
  function ruleAction(r) {
    var options = optionsOf(r);
    if (r.kind === "pattern") return "Use the suggested string (see Patterns)";
    if (r.kind === "write") {
      return "Write " + quoted(r.term) + (r.forms.length ? ", not " + listOf(r.forms.map(quoted)) : "");
    }
    if (options.length) return "Replace with " + listOf(options.map(quoted));
    return "Reword without " + quoted(r.term);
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

  // The tooltip on a flagged word says the same as the script's message.
  function flagTip(r, form, repeats) {
    if (r.kind === "write") return "Write " + quoted(r.term) + ".";
    var options = repeats ? [] : optionsOf(r);
    var fix = options.length
      ? "Use " + options.map(quoted).join(" or ") + " instead."
      : "Reword without " + quoted(r.term) + ".";
    var why = (r.reason || "").trim().replace(/\.+$/, "");
    return "Don't use " + quoted(form) + (why ? ", because " + why : "") + ". " + fix;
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
        el("span", { className: "tip", text: flagTip(r, part[0], repeatsNeighbor(parts, i, r)) })
      ]);
    });
  }

  var STRINGS_SHOWN = 5;

  // The change for one flagged word, said in words: what is written now, and what to write.
  function fixFor(r, form, repeats) {
    if (r.kind === "write") return "Change " + quoted(form) + " to " + quoted(r.term);
    var options = repeats ? [] : optionsOf(r);
    if (options.length) return "Change " + quoted(form) + " to " + listOf(options.map(quoted));
    return "Reword without " + quoted(form);
  }

  // One string: as written with the problem underlined, then the change, then its page.
  function stringRow(s, r) {
    var fixes = [];
    s.parts.forEach(function (part, i) {
      if (!part[1]) return;
      var fix = fixFor(r, part[0], repeatsNeighbor(s.parts, i, r));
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
      el("span", { className: "row-name", text: r.kind === "pattern" ? (r.message || r.term) : r.term })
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
    var rows = rules.filter(function (r) {
      if (category && r.categories.indexOf(category) === -1) return false;
      if (surface && r.surfaces.indexOf(surface) === -1) return false;
      var haystack = [r.standard_id, r.use_instead, r.reason, r.message, r.wording].concat(r.forms).join(" ").toLowerCase();
      return !q || haystack.indexOf(q) !== -1;
    });
    rows.forEach(function (r, i) { ruleRows(r, i).forEach(function (tr) { list.appendChild(tr); }); });
    Object.keys(tileButtons).forEach(function (c) { tileButtons[c].setAttribute("aria-pressed", c === category ? "true" : "false"); });
    document.getElementById("rule-empty").hidden = rows.length > 0;
    document.getElementById("rule-count").textContent = rows.length + " of " + plural(rules.length, "term", "terms");
  }
  [ruleSearch, ruleCategory, ruleSurface].forEach(function (c) { c.addEventListener("input", renderRules); });

  function openCheck(term) {
    ruleSearch.value = term;
    ruleCategory.value = "";
    ruleSurface.value = "";
    renderRules();
    selectTab(document.getElementById("tab-check"));
    // The cards sit above the table on this tab, so bring the matching rows into view.
    document.querySelector("#panel-check .controls").scrollIntoView();
  }

  // Patterns
  var patternFilter = null;
  document.getElementById("pattern-clear").addEventListener("click", function () {
    patternFilter = null;
    renderPatterns();
  });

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

  var VERSIONS_SHOWN = 5;

  // One example of today's wording: the words, then the pages that use them.
  function exampleItem(v) {
    var text = v.parts.length
      ? el("div", { className: "version-text" }, markedParts(v.parts))
      : el("div", { className: "meta", text: "This version's text isn't in this copy." });
    return el("li", {}, [text, el("div", { className: "meta", text: plural(v.pages.length, "page", "pages") })]);
  }

  // The most common versions of the message, from the one on the most pages down.
  var EXAMPLES_SHOWN = 3;

  // A pattern is a few typical examples beside the one string to reuse, then the question for the
  // team, then every version for anyone who wants the evidence. It has no visible headline: the
  // examples say what the message is.
  function patternBlock(p) {
    var examples = p.versions.slice(0, EXAMPLES_SHOWN);
    var label = "Today: " + plural(p.variants, "version", "versions") + " on " + plural(p.pages, "page", "pages");
    var beforeAfter = el("div", { className: "before-after" }, [
      el("div", { className: "ba-side today" }, [
        el("div", { className: "ba-label", text: label }),
        el("ul", { className: "examples" }, examples.map(exampleItem))
      ]),
      el("div", { className: "ba-side suggested" }, [
        el("div", { className: "ba-label", text: "Suggested string" }),
        el("div", { className: "version-text", text: p.shared_wording })
      ])
    ]);

    var list = el("ul", { className: "versions" }, p.versions.slice(0, VERSIONS_SHOWN).map(versionItem));
    var inside = [
      el("p", { className: "meta", text: "Underlined words are ones the suggested string doesn't use." }),
      list
    ];
    var rest = p.versions.slice(VERSIONS_SHOWN);
    if (rest.length) {
      var more = el("button", { className: "linkish", type: "button", text: "Show " + plural(rest.length, "more version", "more versions") });
      more.addEventListener("click", function () {
        rest.forEach(function (v) { list.appendChild(versionItem(v)); });
        more.hidden = true;
      });
      inside.push(more);
    }
    if (p.how_to_use) inside.unshift(el("p", { text: "How to use it: " + p.how_to_use }));
    var all = el("details", { className: "today" }, [
      el("summary", { text: "All " + plural(p.variants, "version", "versions") })
    ].concat(inside));

    return el("article", { className: "pattern", id: "pattern-" + p.pattern_id }, [
      el("h3", { className: "sr-only", text: p.message }),
      beforeAfter,
      el("p", { className: "ask" }, [el("strong", { text: "Question for the team. " }), document.createTextNode(p.question)]),
      all
    ]);
  }

  function renderPatterns() {
    var list = document.getElementById("pattern-list");
    list.textContent = "";
    // The most widely repeated message first.
    var rows = patterns.filter(function (p) { return !patternFilter || p.pattern_id === patternFilter; })
      .sort(function (a, b) { return b.pages - a.pages || b.variants - a.variants; });
    rows.forEach(function (p) { list.appendChild(patternBlock(p)); });
    document.getElementById("pattern-empty").hidden = patterns.length > 0;
    document.getElementById("pattern-filter").hidden = !patternFilter;
    document.getElementById("pattern-count").textContent = "Showing 1 of " + plural(patterns.length, "pattern", "patterns") + ".";
    document.getElementById("pattern-clear").textContent = "Show all";
  }

  function openPattern(id) {
    patternFilter = id;
    renderPatterns();
    selectTab(document.getElementById("tab-patterns"));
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
        el("td", { className: "nowrap", text: s.captured_on }),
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
    selectTab(document.getElementById("tab-source"));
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
        el("td", { className: "nowrap", text: s.captured_on })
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
  // A headline card opens its tab searched for the card's term, with the other filters reset,
  // so the evidence is the first thing on screen.
  var headlineTabs = {
    glossary: { search: glossarySearch, reset: [glossaryStatus, glossaryBasis], render: renderGlossary },
    terms: { search: termSearch, reset: [termStatus, termReview], render: renderTerms }
  };
  var LEAD_CARDS = 2;
  // headlines.csv keeps the value `findings` for the Check tab.
  var tabNames = { findings: "Check", glossary: "Glossary", terms: "Source data", patterns: "Patterns" };
  // The front page leads with this many cards. The rest wait behind "Show more".

  function openHeadline(h) {
    if (h.tab === "findings") return openCheck(h.term);
    if (h.tab === "patterns") return openPattern(h.term);
    var target = headlineTabs[h.tab];
    target.search.value = h.term;
    target.reset.forEach(function (select) { select.value = ""; });
    target.render();
    if (h.tab === "terms") {
      showSource("terms");
      selectTab(document.getElementById("tab-source"));
    } else {
      selectTab(document.getElementById("tab-" + h.tab));
    }
  }

  function card(h) {
    var c = el("button", { className: "card", type: "button" }, [
      el("span", { className: "card-title", text: h.title }),
      el("span", { className: "card-line", text: h.line }),
      el("span", { className: "card-link", text: h.tab === "findings" ? "See the strings" : "Open in " + tabNames[h.tab] })
    ]);
    c.addEventListener("click", function () { openHeadline(h); });
    return c;
  }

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
        " and all the in-product content I could access on my plan. Then I split them into strings: " +
        "sentences, headings, API parameters, buttons, and so on."),
      step("Define.", "I built a glossary of the major terms used across Perplexity content, and took some " +
        "informed guesses at their definitions, retired names, and a list of words to avoid."),
      step("Check.", "I built checks that compare strings with the glossary. " +
        plural(o.breaking_strings, "string has", "strings have") + " at least one problem, like using a word to avoid, " +
        "using a retired name, or using inconsistent capital letters and spelling."),
      step("Patterns.", "I used an LLM to look at places where similar messages are written using different words. " +
        "I built prototype patterns to standardize those messages."),
      step("Skills.", [
        document.createTextNode(" The check is also packaged as "),
        el("a", { href: "https://github.com/kieranforde1/perplexity-content-design-tools/tree/main/pplx-content",
          target: "_blank", rel: "noopener noreferrer", text: "pplx-content skill" }),
        document.createTextNode(", so that anyone at Perplexity can run it on UI text in a prototype or in code, " +
          "or can build it into code review tools to catch term and pattern problems before they ship.")
      ])
    ].forEach(function (li) { steps.appendChild(li); });

    var headlines = data.headlines || [];
    document.getElementById("highlights").hidden = headlines.length === 0;
    document.getElementById("highlights-sub").textContent =
      plural(headlines.length, "inconsistency", "inconsistencies") + " picked out by hand";
    var lead = document.getElementById("headline-cards");
    headlines.slice(0, LEAD_CARDS).forEach(function (h) { lead.appendChild(card(h)); });
    var rest = headlines.slice(LEAD_CARDS);
    if (rest.length) {
      var more = document.getElementById("more-cards");
      var button = document.getElementById("more-cards-button");
      rest.forEach(function (h) { more.appendChild(card(h)); });
      button.hidden = false;
      button.addEventListener("click", function () {
        var open = button.getAttribute("aria-expanded") !== "true";
        button.setAttribute("aria-expanded", open ? "true" : "false");
        more.hidden = !open;
      });
    }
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
