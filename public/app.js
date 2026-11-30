const MIN_SCORE = 0.66; // keep in sync with core/thresholds.py
const $ = (id) => document.getElementById(id);

const SAMPLES = {
    "Overdraft fees": "My bank charged me three overdraft fees in one day even though my paycheck had been deposited that morning. I want to understand why.",
    "Fraud on account": "Someone took $1,800 from my checking account last night with card transactions I never made. My card is still in my wallet and the bank is not answering.",
    "Out of scope": "My landlord will not return my security deposit after I moved out two months ago and he stopped replying to my messages.",
};

const textEl = $("text"), goBtn = $("go");

// ---- sample chips ----
Object.entries(SAMPLES).forEach(([label, text]) => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "chip"; b.textContent = label;
    b.addEventListener("click", () => { textEl.value = text; updateCount(); textEl.focus(); });
    $("samples").appendChild(b);
});

// ---- input state ----
function updateCount() {
    const n = textEl.value.trim().length;
    $("count").textContent = `${textEl.value.length} / 3000`;
    goBtn.disabled = n < 20;
}
textEl.addEventListener("input", updateCount);
textEl.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && !goBtn.disabled) run();
});
$("clear").addEventListener("click", () => { textEl.value = ""; updateCount(); show("empty"); });
goBtn.addEventListener("click", run);

// ---- screens ----
function show(name) {
    ["empty", "loading", "error", "result"].forEach((id) => $(id).classList.toggle("hidden", id !== name));
}
function showError(msg) { $("error").textContent = msg; show("error"); }

// ---- loading animation (visual only; real work happens on the server) ----
function animateSteps() {
    const items = [...document.querySelectorAll("#steps li")];
    items.forEach((li) => li.className = "");
    let i = 0; items[0].classList.add("active");
    const timer = setInterval(() => {
        if (i < items.length - 1) { items[i].className = "done"; i++; items[i].className = "active"; }
    }, 1400);
    return (success) => {
        clearInterval(timer);
        if (success) items.forEach((li) => li.className = "done");
    };
}

// ---- main action ----
async function run() {
    const text = textEl.value.trim();
    if (text.length < 20) return;
    goBtn.disabled = true; goBtn.classList.add("busy");
    show("loading");
    const stop = animateSteps();
    const ctrl = new AbortController();
    const timeout = setTimeout(() => ctrl.abort(), 60000);
    try {
        const res = await fetch("/api/process", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text }), signal: ctrl.signal,
        });
        if (!res.ok) {
            throw new Error(res.status === 422
                ? "Please enter between 20 and 3000 characters."
                : "Analysis failed. Please try again in a moment.");
        }
        const data = await res.json();
        stop(true);
        setTimeout(() => render(data), 350);   // let the last checkmark show
    } catch (e) {
        stop(false);
        if (e.name === "AbortError") showError("The request took too long. Please try again.");
        else if (e instanceof TypeError) showError("Could not reach the server. Check your connection.");
        else showError(e.message);
    } finally {
        clearTimeout(timeout); goBtn.classList.remove("busy"); updateCount();
    }
}

// ---- draw the result (textContent only: never inject server text as HTML) ----
const pretty = (s) => s.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());

function render(d) {
    const ok = d.decision === "ready_for_approval";
    $("banner").className = "banner " + (ok ? "ok" : "warn");
    $("bannerIcon").textContent = ok ? "✓" : "!";
    $("bannerTitle").textContent = ok ? "Ready for approval" : "Escalate to a human";
    $("bannerSub").textContent = ok
        ? "A person should still review the draft before it is sent."
        : "This complaint should not be answered automatically.";

    const reasons = $("reasons"); reasons.replaceChildren();
    (d.reasons || []).forEach((r) => { const li = document.createElement("li"); li.textContent = r; reasons.appendChild(li); });

    $("catBadge").textContent = pretty(d.category); $("catBadge").className = "badge cat-" + d.category;
    $("urgBadge").textContent = d.urgent ? "Urgent" : "Normal priority";
    $("urgBadge").className = "badge " + (d.urgent ? "urgent" : "normal");

    // similarity meter
    const pct = Math.max(0, Math.min(100, d.top_score * 100));
    $("scoreText").textContent = d.top_score.toFixed(3);
    $("meterMark").style.left = (MIN_SCORE * 100) + "%";
    const fill = $("meterFill");
    fill.style.width = "0"; fill.classList.toggle("low", d.top_score < MIN_SCORE);
    requestAnimationFrame(() => requestAnimationFrame(() => { fill.style.width = pct + "%"; }));

    // reply + source
    const hasReply = !!d.draft_reply;
    $("reply").classList.toggle("hidden", !hasReply);
    $("copy").classList.toggle("hidden", !hasReply);
    $("noReply").classList.toggle("hidden", hasReply);
    $("reply").value = d.draft_reply || "";

    const link = $("sourceLink");
    const goodUrl = d.source_url && d.source_url.startsWith("https://");
    $("sourceRow").classList.toggle("hidden", !goodUrl);
    if (goodUrl) { link.href = d.source_url; link.textContent = d.source_url.replace("https://", ""); }

    const list = $("sourceList"); list.replaceChildren();
    const seen = new Set();
    (d.sources || []).forEach((s) => {
        if (seen.has(s.url) || !s.url.startsWith("https://")) return;
        seen.add(s.url);
        const li = document.createElement("li"), a = document.createElement("a");
        a.href = s.url; a.target = "_blank"; a.rel = "noopener noreferrer";
        a.textContent = s.url.replace("https://", ""); li.append(a, ` (${s.score})`);
        list.appendChild(li);
    });

    show("result");
    $("result").scrollIntoView({ behavior: "smooth", block: "nearest" });
}

// ---- copy button + toast ----
function toast(msg) {
    const t = $("toast"); t.textContent = msg; t.classList.add("show");
    setTimeout(() => t.classList.remove("show"), 1800);
}
$("copy").addEventListener("click", async () => {
    try { await navigator.clipboard.writeText($("reply").value); toast("Reply copied"); }
    catch { toast("Could not copy. Select the text and copy manually."); }
});

updateCount();