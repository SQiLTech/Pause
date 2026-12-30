"use strict";
/**
 * Client-side controller for Pause (ATS & Resume Relevance Auditor).
 *
 * Interfaces below mirror the exact JSON contract returned by src/api.py
 * so field-name drift between Python and the browser fails at compile time
 * rather than breaking silently during an audit.
 */
function getEl(id) {
    const el = document.getElementById(id);
    if (!el) {
        throw new Error(`Missing required DOM element: #${id}`);
    }
    return el;
}
function escapeHtml(raw) {
    const div = document.createElement("div");
    div.textContent = raw;
    return div.innerHTML;
}
function renderTags(containerId, items, variantClass) {
    const container = getEl(containerId);
    if (items.length === 0) {
        container.innerHTML = `<span style="font-size:13px;color:var(--mute)">None</span>`;
        return;
    }
    container.innerHTML = items
        .map((skill) => `<span class="tag ${variantClass}">${escapeHtml(skill)}</span>`)
        .join("");
}
const themeBtn = getEl("themeBtn");
themeBtn.onclick = () => {
    const isDark = document.body.getAttribute("data-theme") === "dark";
    document.body.setAttribute("data-theme", isDark ? "" : "dark");
    themeBtn.textContent = isDark ? "Dark Mode" : "Light Mode";
};
const fileIn = getEl("fileIn");
fileIn.onchange = async () => {
    const file = fileIn.files?.[0];
    if (!file)
        return;
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetch("/api/parse-resume", { method: "POST", body: formData });
    const payload = (await res.json());
    if (res.ok && payload.text) {
        getEl("cvBox").value = payload.text;
    }
    else {
        alert(payload.detail || "Could not parse uploaded resume.");
    }
};
getEl("sampleBtn").onclick = () => {
    getEl("cvBox").value = [
        "Saschia Mutongoza | melbourne@example.com | https://github.com",
        "Technical Skills",
        "Python, PostgreSQL, SQL, Docker, FastAPI, TypeScript, Git, Linux",
        "Experience",
        "- Architected a RAM-only ETL pipeline in Python and PostgreSQL ingesting 780 postings daily across official APIs.",
        "- Built a FastAPI backend and unit-tested deterministic regex extractors with 100% pass rate.",
        "- Worked weekend barista shifts preparing espresso drinks and balancing till receipts.",
    ].join("\n");
    getEl("jdBox").value = [
        "Junior Data & Full-Stack Engineer",
        "Required Qualifications:",
        "- Proficiency in Python, SQL, PostgreSQL, and TypeScript.",
        "- Hands-on experience building ETL pipelines, REST APIs, and Docker containers.",
        "Preferred Qualifications:",
        "- Exposure to AWS, Apache Airflow, or Terraform is a plus.",
    ].join("\n");
};
getEl("runBtn").onclick = async () => {
    const cvText = getEl("cvBox").value;
    const jdText = getEl("jdBox").value;
    const res = await fetch("/api/audit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ cv_text: cvText, jd_text: jdText }),
    });
    if (!res.ok) {
        const err = (await res.json());
        alert(err.detail || "Audit request failed.");
        return;
    }
    const data = (await res.json());
    getEl("results").style.display = "block";
    getEl("sOverall").textContent = `${data.overall_score}%`;
    getEl("sSkill").textContent = `${data.breakdown.skill_coverage_pct}%`;
    getEl("sSem").textContent = `${data.breakdown.domain_similarity_pct}%`;
    getEl("sImp").textContent = `${data.breakdown.impact_density_pct}%`;
    getEl("sAts").textContent = `${data.breakdown.ats_hygiene_pct}%`;
    renderTags("mReq", data.skills.matched_required, "");
    renderTags("missReq", data.skills.missing_required, "miss");
    renderTags("missPref", data.skills.missing_preferred, "pref");
    getEl("atsList").innerHTML = data.ats_checks
        .map((item) => `<div class="check-row"><div><strong>${escapeHtml(item.check)}</strong>` +
        `<div style="font-size:12px;color:var(--mute)">${escapeHtml(item.detail)}</div></div>` +
        `<span>${item.passed ? "PASS" : "FIX"}</span></div>`)
        .join("");
    getEl("pruneSub").textContent =
        `Found ${data.prune_count} low-relevance bullet(s) that dilute focus for this role.`;
    getEl("bulletList").innerHTML = data.bullets
        .map((b) => {
        const isPrune = b.verdict === "Prune / Condense";
        const accentColor = isPrune ? "var(--bad)" : "var(--accent)";
        return (`<div class="bullet-item ${isPrune ? "prune" : "keep"}">` +
            `<span class="verdict" style="color:${accentColor}">${escapeHtml(b.verdict)} (${b.relevance_score}%)</span>` +
            `<div style="font-weight:600;margin-bottom:4px">${escapeHtml(b.bullet)}</div>` +
            `<div style="font-size:13px;color:var(--mute)">${escapeHtml(b.reason)}</div></div>`);
    })
        .join("");
};
