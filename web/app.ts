/**
 * Client-side controller for Pause (ATS & Resume Relevance Auditor).
 *
 * Interfaces below mirror the exact JSON contract returned by src/api.py
 * so field-name drift between Python and the browser fails at compile time
 * rather than breaking silently during an audit.
 */

interface ScoreBreakdown {
  skill_coverage_pct: number;
  domain_similarity_pct: number;
  impact_density_pct: number;
  ats_hygiene_pct: number;
}

interface SkillGap {
  matched_required: string[];
  missing_required: string[];
  matched_preferred: string[];
  missing_preferred: string[];
  extra_cv_skills: string[];
}

interface AtsCheck {
  check: string;
  passed: boolean;
  detail: string;
}

interface BulletAudit {
  bullet: string;
  relevance_score: number;
  matched_skills: string[];
  verdict: "Keep (Strong Evidence)" | "Keep (Supporting)" | "Prune / Condense";
  reason: string;
}

interface AuditResponse {
  overall_score: number;
  breakdown: ScoreBreakdown;
  skills: SkillGap;
  ats_checks: AtsCheck[];
  bullets: BulletAudit[];
  prune_count: number;
}

function getEl<T extends HTMLElement>(id: string): T {
  const el = document.getElementById(id);
  if (!el) {
    throw new Error(`Missing required DOM element: #${id}`);
  }
  return el as T;
}

function escapeHtml(raw: string): string {
  const div = document.createElement("div");
  div.textContent = raw;
  return div.innerHTML;
}

function renderTags(containerId: string, items: string[], variantClass: string): void {
  const container = getEl<HTMLElement>(containerId);
  if (items.length === 0) {
    container.innerHTML = `<span style="font-size:13px;color:var(--mute)">None</span>`;
    return;
  }
  container.innerHTML = items
    .map((skill) => `<span class="tag ${variantClass}">${escapeHtml(skill)}</span>`)
    .join("");
}

const themeBtn = getEl<HTMLButtonElement>("themeBtn");
themeBtn.onclick = (): void => {
  const isDark = document.body.getAttribute("data-theme") === "dark";
  document.body.setAttribute("data-theme", isDark ? "" : "dark");
  themeBtn.textContent = isDark ? "Dark Mode" : "Light Mode";
};

const fileIn = getEl<HTMLInputElement>("fileIn");
fileIn.onchange = async (): Promise<void> => {
  const file = fileIn.files?.[0];
  if (!file) return;

  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch("/api/parse-resume", { method: "POST", body: formData });
  const payload = (await res.json()) as { text?: string; detail?: string };
  if (res.ok && payload.text) {
    getEl<HTMLTextAreaElement>("cvBox").value = payload.text;
  } else {
    alert(payload.detail || "Could not parse uploaded resume.");
  }
};

getEl<HTMLButtonElement>("sampleBtn").onclick = (): void => {
  getEl<HTMLTextAreaElement>("cvBox").value = [
    "Saschia Mutongoza | melbourne@example.com | https://github.com",
    "Technical Skills",
    "Python, PostgreSQL, SQL, Docker, FastAPI, TypeScript, Git, Linux",
    "Experience",
    "- Architected a RAM-only ETL pipeline in Python and PostgreSQL ingesting 780 postings daily across official APIs.",
    "- Built a FastAPI backend and unit-tested deterministic regex extractors with 100% pass rate.",
    "- Worked weekend barista shifts preparing espresso drinks and balancing till receipts.",
  ].join("\n");

  getEl<HTMLTextAreaElement>("jdBox").value = [
    "Junior Data & Full-Stack Engineer",
    "Required Qualifications:",
    "- Proficiency in Python, SQL, PostgreSQL, and TypeScript.",
    "- Hands-on experience building ETL pipelines, REST APIs, and Docker containers.",
    "Preferred Qualifications:",
    "- Exposure to AWS, Apache Airflow, or Terraform is a plus.",
  ].join("\n");
};

getEl<HTMLButtonElement>("runBtn").onclick = async (): Promise<void> => {
  const cvText = getEl<HTMLTextAreaElement>("cvBox").value;
  const jdText = getEl<HTMLTextAreaElement>("jdBox").value;

  const res = await fetch("/api/audit", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ cv_text: cvText, jd_text: jdText }),
  });

  if (!res.ok) {
    const err = (await res.json()) as { detail?: string };
    alert(err.detail || "Audit request failed.");
    return;
  }

  const data = (await res.json()) as AuditResponse;
  getEl<HTMLElement>("results").style.display = "block";
  getEl<HTMLElement>("sOverall").textContent = `${data.overall_score}%`;
  getEl<HTMLElement>("sSkill").textContent = `${data.breakdown.skill_coverage_pct}%`;
  getEl<HTMLElement>("sSem").textContent = `${data.breakdown.domain_similarity_pct}%`;
  getEl<HTMLElement>("sImp").textContent = `${data.breakdown.impact_density_pct}%`;
  getEl<HTMLElement>("sAts").textContent = `${data.breakdown.ats_hygiene_pct}%`;

  renderTags("mReq", data.skills.matched_required, "");
  renderTags("missReq", data.skills.missing_required, "miss");
  renderTags("missPref", data.skills.missing_preferred, "pref");

  getEl<HTMLElement>("atsList").innerHTML = data.ats_checks
    .map(
      (item) =>
        `<div class="check-row"><div><strong>${escapeHtml(item.check)}</strong>` +
        `<div style="font-size:12px;color:var(--mute)">${escapeHtml(item.detail)}</div></div>` +
        `<span>${item.passed ? "PASS" : "FIX"}</span></div>`
    )
    .join("");

  getEl<HTMLElement>("pruneSub").textContent =
    `Found ${data.prune_count} low-relevance bullet(s) that dilute focus for this role.`;

  getEl<HTMLElement>("bulletList").innerHTML = data.bullets
    .map((b) => {
      const isPrune = b.verdict === "Prune / Condense";
      const accentColor = isPrune ? "var(--bad)" : "var(--accent)";
      return (
        `<div class="bullet-item ${isPrune ? "prune" : "keep"}">` +
        `<span class="verdict" style="color:${accentColor}">${escapeHtml(b.verdict)} (${b.relevance_score}%)</span>` +
        `<div style="font-weight:600;margin-bottom:4px">${escapeHtml(b.bullet)}</div>` +
        `<div style="font-size:13px;color:var(--mute)">${escapeHtml(b.reason)}</div></div>`
      );
    })
    .join("");
};
